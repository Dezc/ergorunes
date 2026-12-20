"""Point d'entrée (python -m ergorunes, ou ErgoRunes.exe).

python -m ergorunes                 appli résidente (icône, raccourci)
python -m ergorunes dry <image>     lit l'image et affiche le classement dans la console
python -m ergorunes demo <image>    affiche les fenêtres comme si l'écran était l'image
python -m ergorunes refresh [--force]
"""

import argparse
import logging
import logging.handlers
import sys
from pathlib import Path

from .config import load_config
from .fmt import format_age, format_chaos
from .paths import LOG_FILE, PRICES_FILE, ensure_data_dir

log = logging.getLogger("ergorunes")


def setup_logging(console: bool):
    ensure_data_dir()
    handlers: list[logging.Handler] = [
        logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    ]
    if console and sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s · %(message)s",
        handlers=handlers,
    )


def _book(cfg, prix_dir: str | None):
    from .prices import PriceBook, PriceStore

    if prix_dir:
        return PriceBook.from_fixture_dir(Path(prix_dir), league=cfg["ligue"])
    store = PriceStore(PRICES_FILE, cfg["ligue"], cfg["types_ninja"])
    store.load_cache()
    if store.is_stale():
        msg = store.refresh()
        log.info("Prix : %s", msg)
    return store.snapshot()


def _print_ranking(entries, book, info=None):
    from .analysis import rank

    ranked = rank(entries)
    print(f"Prix poe.ninja : {format_age(book.age_s()) if book.fetched_at else 'enregistrés (tests)'} · {len(book.prices)} objets")
    if info:
        print(f"OCR {info['ocr_s'] * 1000:.0f} ms · lignes brutes : {info['lignes_ocr']}")
    if not ranked:
        print("Aucune ligne lue.")
        return
    width = max(len(e.label) for e in ranked)
    for i, e in enumerate(ranked, 1):
        star = "*" if i == 1 and e.total is not None else " "
        unit = f"({format_chaos(e.unit)}/u)" if e.qty > 1 and e.unit is not None else ""
        extra = "" if e.name else f"  [lu : {e.text!r}]"
        print(f"{star}{i:>2}. {e.label:<{width}}  {format_chaos(e.total):>9}  {unit}{extra}")


def _read_image(args, cfg, book):
    from . import capture
    from .app import Reader

    img = capture.load_screen_image(Path(args.image), scale=args.echelle)
    layout = capture.image_layout(img, cfg["zone"])
    entries, info = Reader(cfg).read_band(capture.crop_band(img, layout.band), layout, book)
    return img, layout, entries, info


def cmd_dry(args, cfg):
    book = _book(cfg, args.prix)
    img, layout, entries, info = _read_image(args, cfg, book)
    print(f"Image {img.width}x{img.height} · bande lue {layout.band} · agrandissement x{layout.upscale}")
    _print_ranking(entries, book, info)
    return 0


def cmd_demo(args, cfg):
    import time
    import tkinter as tk

    from PIL import ImageTk

    from . import winapi
    from .overlay import Overlay, PassiveWindow

    winapi.set_dpi_aware()
    book = _book(cfg, args.prix)
    img, layout, entries, info = _read_image(args, cfg, book)
    _print_ranking(entries, book, info)

    fg_before = winapi.foreground()
    root = tk.Tk()
    root.withdraw()
    backdrop = None
    if not args.sans_fond:
        backdrop = PassiveWindow(root, transparent_key=False, alpha=1.0)
        backdrop._photo = ImageTk.PhotoImage(img)
        backdrop.place(0, 0, img.width, img.height)
        backdrop.canvas.create_image(0, 0, image=backdrop._photo, anchor="nw")
        backdrop.show()
    overlay = Overlay(root)
    overlay.show(entries, layout, None if entries else "ErgoRunes : aucun objet reconnu")
    root.update()

    def verify():
        fg_after = winapi.foreground()
        print(f"Premier plan avant : {fg_before:#x} · après : {fg_after:#x} · inchangé : {fg_before == fg_after}")
        pw = overlay.labels
        w = pw.win
        x, y = w.winfo_rootx() + 12, w.winfo_rooty() + w.winfo_height() // 2
        hit = winapi.window_at(x, y)
        print(
            f"étiquettes : hwnd {pw.hwnd:#x}, style étendu {winapi.ex_style(pw.hwnd):#x}, "
            f"fenêtre sous la souris en ({x},{y}) : {hit:#x} · clic traversant : {hit != pw.hwnd}"
        )

    if args.verif:
        root.after(800, verify)
    root.after(int(args.duree * 1000), root.quit)
    t0 = time.time()
    root.mainloop()
    overlay.destroy()
    if backdrop:
        backdrop.destroy()
    root.destroy()
    log.info("Démo terminée après %.1f s", time.time() - t0)
    return 0


def cmd_refresh(args, cfg):
    from .prices import PriceStore

    store = PriceStore(PRICES_FILE, cfg["ligue"], cfg["types_ninja"])
    store.load_cache()
    print(store.refresh(force=args.force))
    return 0


def _attach_console():
    """Exécutable sans console : en ligne de commande, écrire dans la console qui l'a lancé."""
    import ctypes

    if ctypes.windll.kernel32.AttachConsole(-1):
        sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        sys.stderr = sys.stdout


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ergorunes", description="Prix poe.ninja du panneau Runeshape Combinations")
    sub = parser.add_subparsers(dest="cmd")
    p = sub.add_parser("run", help="appli résidente (par défaut)")
    p = sub.add_parser("dry", help="lit une image et affiche le classement")
    p.add_argument("image")
    p.add_argument("--echelle", type=float, default=1.0, help="réduit l'image (0.675 : 1600 px -> 1080 px de haut)")
    p.add_argument("--prix", help="dossier de réponses poe.ninja enregistrées (au lieu du cache)")
    p = sub.add_parser("demo", help="affiche les étiquettes comme si l'écran était l'image")
    p.add_argument("image")
    p.add_argument("--echelle", type=float, default=1.0, help="réduit l'image (0.675 : 1600 px -> 1080 px de haut)")
    p.add_argument("--prix", help="dossier de réponses poe.ninja enregistrées (au lieu du cache)")
    p.add_argument("--duree", type=float, default=None, help="secondes d'affichage (défaut : config)")
    p.add_argument("--sans-fond", action="store_true", help="ne pas afficher l'image en fond")
    p.add_argument("--verif", action="store_true", help="contrôle du focus et des clics traversants")
    p = sub.add_parser("refresh", help="rafraîchit les prix (au plus une fois par heure)")
    p.add_argument("--force", action="store_true", help="ignore le délai d'une heure (plancher de 5 min)")
    args = parser.parse_args(argv)
    if sys.stdout is None and (args.cmd or "run") != "run":
        _attach_console()
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    cmd = args.cmd or "run"
    setup_logging(console=cmd != "run")
    cfg = load_config()
    try:
        if cmd == "run":
            from .app import App

            return App(cfg).run()
        if cmd == "dry":
            return cmd_dry(args, cfg)
        if cmd == "demo":
            if args.duree is None:
                args.duree = float(cfg["duree_affichage_s"])
            return cmd_demo(args, cfg)
        if cmd == "refresh":
            return cmd_refresh(args, cfg)
    except Exception:
        log.exception("Erreur (%s)", cmd)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
