"""Étiquettes de prix par-dessus le jeu, à droite de chaque ligne du panneau.

La fenêtre est créée une fois, rendue passive (jamais de focus, clics transmis à ce qui est
dessous), puis montrée et cachée par Win32 sans jamais être activée. Les tailles suivent la
hauteur du jeu.
"""

import logging
import tkinter as tk
import tkinter.font as tkfont

from . import winapi
from .analysis import Entry, best
from .fmt import format_chaos
from .geometry import Layout

log = logging.getLogger(__name__)

KEY = "#ff00fe"  # couleur rendue transparente
BG = "#15120e"
BG_BEST = "#2b2210"
BORDER = "#4d4128"
GOLD = "#f6c544"
TEXT = "#ece5d3"
DIM = "#9a9283"
FAMILY = "Segoe UI"

# Tailles en fractions de la hauteur du jeu (valeurs validées en 1600 px de haut).
FONT_H = 24 / 1600
FONT_BEST_H = 30 / 1600
FONT_MSG_H = 20 / 1600
GAP_H = 29 / 1600  # écart entre le bord droit des lignes et les étiquettes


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
    def __init__(self, root: tk.Misc):
        self.root = root
        self.labels = PassiveWindow(root, transparent_key=True)
        self._fonts: dict[tuple, tkfont.Font] = {}

    def _font(self, unit: float, frac: float, bold: bool = True) -> tkfont.Font:
        px = max(11, round(unit * frac))
        key = (px, bold)
        if key not in self._fonts:
            self._fonts[key] = tkfont.Font(root=self.root, family=FAMILY, size=-px, weight="bold" if bold else "normal")
        return self._fonts[key]

    @property
    def visible(self) -> bool:
        return self.labels.visible

    def hide(self):
        self.labels.hide()

    def destroy(self):
        self.labels.destroy()

    def show(self, entries: list[Entry], layout: Layout, message: str | None = None):
        """Une étiquette par ligne, la plus chère en doré ; sans ligne, un court message près du panneau."""
        self.hide()
        unit = layout.unit
        c = self.labels.canvas
        c.delete("all")
        padx, pady = max(6, round(unit * 10 / 1600)), max(2, round(unit * 3 / 1600))
        radius = max(4, round(unit * 8 / 1600))
        if not entries:
            font = self._font(unit, FONT_MSG_H)
            text = message or "Aucun objet reconnu"
            th = font.metrics("linespace")
            w, h = font.measure(text) + 2 * padx + 4, th + 2 * pady + 4
            x, y = layout.game.x + round(unit * 0.05), layout.game.y + round(unit * 0.10)
            self.labels.place(x, y, w, h)
            _rounded(c, 1, 1, w - 2, h - 2, radius, fill=BG, outline=BORDER)
            c.create_text(1 + padx, h / 2, text=text, anchor="w", font=font, fill=DIM)
            self.labels.show()
            return

        top = best(entries)
        font, font_best = self._font(unit, FONT_H), self._font(unit, FONT_BEST_H)
        items = []
        for e in entries:
            is_top = e is top
            f = font_best if is_top else font
            items.append((e, format_chaos(e.total), f, is_top))
        margin = font_best.metrics("linespace")
        x0 = round(max(e.x + e.w for e in entries) + unit * GAP_H)
        y0 = round(min(e.y for e in entries) - margin)
        y1 = round(max(e.y + e.h for e in entries) + margin)
        w = max(f.measure(t) for _, t, f, _ in items) + 2 * padx + 6
        self.labels.place(x0, y0, w, y1 - y0)
        for e, text, f, is_top in items:
            cy = e.y + e.h / 2 - y0
            th = f.metrics("linespace")
            bw = f.measure(text) + 2 * padx
            _rounded(
                c, 1, cy - th / 2 - pady, 1 + bw, cy + th / 2 + pady, radius,
                fill=BG_BEST if is_top else BG, outline=GOLD if is_top else BORDER, width=2 if is_top else 1,
            )
            color = GOLD if is_top else (DIM if e.total is None else TEXT)
            c.create_text(1 + padx, cy, text=text, anchor="w", font=f, fill=color)
        self.labels.show()
