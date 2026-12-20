"""Fenêtres d'affichage par-dessus le jeu : étiquettes à droite des lignes et tooltip du côté droit.

Les deux fenêtres sont créées une fois, rendues passives (jamais de focus, clics transmis
à ce qui est dessous), puis montrées et cachées par Win32 sans jamais être activées.
"""

import logging
import tkinter as tk
import tkinter.font as tkfont

from . import winapi
from .analysis import Entry, rank
from .fmt import format_age, format_chaos

log = logging.getLogger(__name__)

KEY = "#ff00fe"  # couleur rendue transparente dans la fenêtre des étiquettes
BG = "#15120e"
BG_BEST = "#2b2210"
BORDER = "#4d4128"
GOLD = "#f6c544"
TEXT = "#ece5d3"
DIM = "#9a9283"
FAMILY = "Segoe UI"


def _rounded(canvas: tk.Canvas, x0, y0, x1, y1, r, **kw):
    pts = [
        x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
        x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


class PassiveWindow:
    def __init__(self, root: tk.Misc, transparent_key: bool, alpha: float = 1.0):
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.geometry("1x1+-4000+-4000")
        bg = KEY if transparent_key else BG
        self.win.configure(bg=bg)
        self.canvas = tk.Canvas(self.win, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        if transparent_key:
            self.win.attributes("-transparentcolor", KEY)
        else:
            self.win.attributes("-alpha", alpha)
        self.win.update_idletasks()
        self.win.update()
        self.hwnd = winapi.root_hwnd(self.canvas)
        winapi.make_passive(self.hwnd)
        winapi.hide(self.hwnd)
        self.visible = False

    def place(self, x: int, y: int, w: int, h: int):
        self.win.geometry(f"{int(w)}x{int(h)}+{int(x)}+{int(y)}")
        self.canvas.configure(width=int(w), height=int(h))
        self.win.update_idletasks()

    def show(self):
        winapi.show_passive(self.hwnd)
        self.visible = True

    def hide(self):
        winapi.hide(self.hwnd)
        self.visible = False

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass


class Overlay:
    def __init__(self, root: tk.Misc, cfg: dict):
        self.cfg = cfg
        self.font = tkfont.Font(root=root, family=FAMILY, size=-24, weight="bold")
        self.font_best = tkfont.Font(root=root, family=FAMILY, size=-30, weight="bold")
        self.font_small = tkfont.Font(root=root, family=FAMILY, size=-18)
        self.font_title = tkfont.Font(root=root, family=FAMILY, size=-19, weight="bold")
        self.labels = PassiveWindow(root, transparent_key=True)
        self.tip = PassiveWindow(root, transparent_key=False, alpha=0.94)

    @property
    def visible(self) -> bool:
        return self.labels.visible or self.tip.visible

    def hide(self):
        self.labels.hide()
        self.tip.hide()

    def destroy(self):
        self.labels.destroy()
        self.tip.destroy()

    # -- affichage -----------------------------------------------------------
    def show(self, entries: list[Entry], price_age_s: float | None, message: str | None = None, footer: str | None = None):
        self.hide()
        ranked = rank(entries)
        top = ranked[0] if ranked and ranked[0].total is not None else None
        if entries:
            self._draw_labels(entries, top)
        self._draw_tip(ranked, top, price_age_s, message, footer)
        if entries:
            self.labels.show()
        self.tip.show()

    def _draw_labels(self, entries: list[Entry], top: Entry | None):
        zone = self.cfg["zone"]
        margin = 30
        x0 = int(zone["x"]) + int(zone["largeur"]) + int(self.cfg["etiquettes"]["decalage_x"])
        y0 = int(zone["y"]) - margin
        h = int(zone["hauteur"]) + 2 * margin
        items = []
        for e in entries:
            is_top = e is top
            font = self.font_best if is_top else self.font
            text = format_chaos(e.total)
            items.append((e, text, font, is_top))
        padx, pady = 10, 3
        w = max(f.measure(t) for _, t, f, _ in items) + 2 * padx + 4
        self.labels.place(x0, y0, w, h)
        c = self.labels.canvas
        c.delete("all")
        for e, text, font, is_top in items:
            cy = e.y + e.h / 2 - y0
            th = font.metrics("linespace")
            bw = font.measure(text) + 2 * padx
            _rounded(
                c, 1, cy - th / 2 - pady, 1 + bw, cy + th / 2 + pady, 8,
                fill=BG_BEST if is_top else BG, outline=GOLD if is_top else BORDER, width=2 if is_top else 1,
            )
            color = GOLD if is_top else (DIM if e.total is None else TEXT)
            c.create_text(1 + padx, cy, text=text, anchor="w", font=font, fill=color)

    def _draw_tip(self, ranked: list[Entry], top: Entry | None, price_age_s, message, footer=None):
        pad, gap = 18, 36
        title = "Runeshape · valeur en chaos"
        if footer is None:
            footer = "Prix poe.ninja · " + format_age(price_age_s) if price_age_s is not None else "Prix poe.ninja indisponibles"
        rows = []
        for e in ranked:
            is_top = e is top
            font = self.font_best if is_top else self.font
            unit = f"  {format_chaos(e.unit)}/u" if (e.qty > 1 and e.unit is not None) else ""
            if e.name is None:
                unit = "  (non reconnu)"
            elif e.unit is None:
                unit = "  (sans prix)"
            rows.append((e, e.label, unit, format_chaos(e.total), font, is_top))
        if message:
            rows_w = self.font.measure(message)
        else:
            rows_w = 0
        name_w = max((f.measure(lbl) + self.font_small.measure(u) for _, lbl, u, _, f, _ in rows), default=0)
        val_w = max((f.measure(v) for _, _, _, v, f, _ in rows), default=0)
        bar = 6
        inner = max(bar + 10 + name_w + gap + val_w, rows_w, self.font_title.measure(title), self.font_small.measure(footer))
        w = int(inner + 2 * pad)
        row_h = {True: self.font_best.metrics("linespace") + 14, False: self.font.metrics("linespace") + 8}
        title_h = self.font_title.metrics("linespace") + 10
        foot_h = self.font_small.metrics("linespace") + 8
        body_h = sum(row_h[r[5]] for r in rows) + (self.font.metrics("linespace") + 8 if message else 0)
        h = int(pad + title_h + body_h + 6 + foot_h + pad)

        sw, _ = winapi.screen_size()
        tcfg = self.cfg["tooltip"]
        x = sw - int(tcfg["marge_droite"]) - w
        y = int(tcfg["haut"])
        self.tip.place(x, y, w, h)
        c = self.tip.canvas
        c.delete("all")
        c.create_rectangle(0, 0, w - 1, h - 1, outline=BORDER, width=2)
        cy = pad
        c.create_text(pad, cy, text=title, anchor="nw", font=self.font_title, fill=DIM)
        cy += title_h
        if message:
            c.create_text(pad, cy + 4, text=message, anchor="nw", font=self.font, fill=TEXT)
            cy += self.font.metrics("linespace") + 8
        for e, lbl, unit, val, font, is_top in rows:
            rh = row_h[is_top]
            mid = cy + rh / 2
            if is_top:
                c.create_rectangle(pad - 8, cy + 2, w - pad + 8, cy + rh - 2, fill=BG_BEST, outline=GOLD, width=2)
                c.create_rectangle(pad - 8, cy + 2, pad - 8 + bar, cy + rh - 2, fill=GOLD, outline=GOLD)
            color = GOLD if is_top else (DIM if e.total is None else TEXT)
            tx = pad + bar + 10
            c.create_text(tx, mid, text=lbl, anchor="w", font=font, fill=color)
            if unit:
                c.create_text(tx + font.measure(lbl), mid + 2, text=unit, anchor="w", font=self.font_small, fill=DIM)
            c.create_text(w - pad, mid, text=val, anchor="e", font=font, fill=color)
            cy += rh
        cy += 6
        c.create_line(pad, cy, w - pad, cy, fill=BORDER)
        c.create_text(pad, cy + 4, text=footer, anchor="nw", font=self.font_small, fill=DIM)
