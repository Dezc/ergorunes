"""Appli résidente : raccourci global, lecture du panneau, affichage, icône."""

import logging
import queue
import threading
import time
import tkinter as tk

from . import capture, ocr, winapi
from .analysis import Entry, analyze
from .fmt import format_age
from .matching import NameMatcher
from .paths import PRICES_FILE
from .prices import PriceBook, PriceStore

log = logging.getLogger(__name__)


class Reader:
    """Capture (ou image) -> OCR -> objets valorisés. Le rapprocheur suit le carnet de prix."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._matcher: NameMatcher | None = None
        self._matcher_book: PriceBook | None = None
        self._lock = threading.Lock()

    def matcher(self, book: PriceBook) -> NameMatcher:
        with self._lock:
            if self._matcher is None or self._matcher_book is not book:
                self._matcher = NameMatcher(book.names(), cutoff=float(self.cfg["seuil_rapprochement"]))
                self._matcher_book = book
            return self._matcher

    def read_image(self, img, book: PriceBook) -> tuple[list[Entry], dict]:
        zone = self.cfg["zone"]
        t0 = time.perf_counter()
        lines = ocr.recognize(img)
        t1 = time.perf_counter()
        entries = analyze(lines, self.matcher(book), book, origin=(int(zone["x"]), int(zone["y"])))
        t2 = time.perf_counter()
        return entries, {"ocr_s": t1 - t0, "analyse_s": t2 - t1, "lignes_ocr": [ln.text for ln in lines]}


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.store = PriceStore(PRICES_FILE, cfg["ligue"], cfg["types_ninja"])
        self.reader = Reader(cfg)
        self.events: queue.Queue = queue.Queue()
        self.busy = False
        self.shown_keys: tuple | None = None
        self._hide_job = None

    # -- démarrage -----------------------------------------------------------
    def run(self) -> int:
        if not winapi.acquire_single_instance():
            log.info("ErgoRunes tourne déjà, sortie")
            return 0
        winapi.set_dpi_aware()
        self.store.load_cache()
        self.store.on_change = lambda: self.events.put(("prices", None))
        self.store.refresh_if_stale_async(done=lambda m: log.info("Démarrage : %s", m))

        self.root = tk.Tk()
        self.root.withdraw()
        from .overlay import Overlay

        self.overlay = Overlay(self.root, self.cfg)

        self.hotkey = winapi.HotkeyThread(
            self.cfg["raccourci"],
            lambda: self.events.put(("hotkey", None)),
            on_state=lambda ok: self.events.put(("hotkey_state", ok)),
        )
        self.hotkey.start()
        self.hotkey.ready.wait(2)

        from .tray import Tray

        self.tray = Tray(
            on_refresh=lambda: self.events.put(("refresh", False)),
            on_force=lambda: self.events.put(("refresh", True)),
            on_quit=lambda: self.events.put(("quit", None)),
        )
        self.tray.start()
        self._update_title()
        log.info("ErgoRunes prêt, raccourci %s", self.cfg["raccourci"])

        self.root.after(50, self._poll)
        self.root.mainloop()
        return 0

    def _update_title(self):
        book = self.store.snapshot()
        key = self.cfg["raccourci"] if self.hotkey.ok else f"{self.cfg['raccourci']} pris par une autre appli"
        self.tray.set_title(f"ErgoRunes · {key} · prix {format_age(book.age_s())}")

    def _on_hotkey_state(self, ok):
        self._update_title()
        if ok:
            self.tray.notify(f"Raccourci {self.cfg['raccourci']} actif")
        else:
            self.tray.notify(
                f"Raccourci {self.cfg['raccourci']} déjà pris par une autre appli. "
                "Libère-le ou change « raccourci » dans config.json."
            )

    # -- boucle tkinter ------------------------------------------------------
    def _poll(self):
        try:
            while True:
                kind, arg = self.events.get_nowait()
                handler = getattr(self, f"_on_{kind}")
                handler(arg)
        except queue.Empty:
            pass
        self.root.after(50, self._poll)

    def _on_hotkey(self, _):
        if self.busy:
            return
        self.busy = True
        visible_before = self.overlay.visible
        self._cancel_hide()
        self.overlay.hide()
        self.store.refresh_if_stale_async(done=lambda m: log.info("Raccourci : %s", m))
        book = self.store.snapshot()

        def work():
            try:
                img = capture.grab_screen(self.cfg["zone"])
                entries, info = self.reader.read_image(img, book)
                log.info("Lecture : %d objets en %.2f s (OCR %s)", len(entries), info["ocr_s"], info["lignes_ocr"])
                self.events.put(("result", (entries, visible_before, None)))
            except Exception:
                log.exception("Lecture en échec")
                self.events.put(("result", ([], visible_before, "Erreur de lecture (voir le journal)")))

        threading.Thread(target=work, name="ergorunes-lecture", daemon=True).start()

    def _on_result(self, arg):
        entries, visible_before, error = arg
        self.busy = False
        keys = tuple(e.key for e in entries)
        if visible_before and entries and keys == self.shown_keys:
            # Même écran qu'affiché : le second appui ferme.
            self.shown_keys = None
            return
        message = error or (None if entries else "Aucune ligne lue · panneau Runeshape ouvert ?")
        self.overlay.show(entries, self.store.snapshot().age_s(), message)
        self.shown_keys = keys
        delay = float(self.cfg["duree_affichage_s"]) if entries else min(4.0, float(self.cfg["duree_affichage_s"]))
        self._hide_job = self.root.after(int(delay * 1000), self._on_timeout)

    def _on_timeout(self):
        self._hide_job = None
        self.overlay.hide()
        self.shown_keys = None

    def _cancel_hide(self):
        if self._hide_job is not None:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None

    def _on_refresh(self, force):
        self.store.refresh_async(force, done=lambda m: (log.info("Menu : %s", m), self.tray.notify(m)))

    def _on_prices(self, _):
        self._update_title()

    def _on_quit(self, _):
        log.info("Arrêt demandé")
        self.hotkey.stop()
        self.tray.stop()
        self.overlay.destroy()
        self.root.quit()
