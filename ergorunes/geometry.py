"""Où lire et où afficher : fenêtre du jeu, bande lue, tailles proportionnelles à la hauteur du jeu.

L'interface de PoE2 se met à l'échelle sur la hauteur de la fenêtre et le panneau Runeshape est ancré
à gauche : la bande lue se calcule en fractions de la hauteur, depuis le coin haut gauche du jeu.
Mesures sur la capture 3840x1600 : panneau x 75, y 223, l 735, h 805 (soit 0,047 / 0,139 / 0,459 / 0,503 H).
"""

from dataclasses import dataclass

# Bande lue en mode auto, en fractions de la hauteur du jeu (marge confortable autour du panneau).
BAND_X, BAND_Y, BAND_W, BAND_H = 0.02, 0.08, 0.56, 0.66
# Sous cette hauteur de jeu, l'image est agrandie x2 avant l'OCR (texte trop petit sinon).
UPSCALE_BELOW_H = 1300


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h


@dataclass(frozen=True)
class Layout:
    game: Rect  # zone cliente du jeu, pixels écran
    band: Rect  # zone lue, pixels écran

    @property
    def unit(self) -> float:
        """Hauteur du jeu : toutes les tailles d'affichage en dépendent."""
        return float(self.game.h)

    @property
    def upscale(self) -> int:
        return 2 if self.game.h < UPSCALE_BELOW_H else 1


def band_for(game: Rect, zone_cfg) -> Rect:
    if isinstance(zone_cfg, dict):
        return Rect(int(zone_cfg["x"]), int(zone_cfg["y"]), int(zone_cfg["largeur"]), int(zone_cfg["hauteur"]))
    h = game.h
    x = game.x + round(BAND_X * h)
    y = game.y + round(BAND_Y * h)
    w = min(round(BAND_W * h), game.right - x)
    bh = min(round(BAND_H * h), game.bottom - y)
    return Rect(x, y, max(w, 1), max(bh, 1))


def layout_for(game: Rect, zone_cfg="auto") -> Layout:
    return Layout(game, band_for(game, zone_cfg))


def find_game_rect() -> Rect | None:
    """Zone cliente de la fenêtre de PoE2 en pixels écran (None si absente ou réduite)."""
    from . import winapi

    return winapi.game_client_rect()


def screen_layout(zone_cfg="auto") -> Layout:
    from . import winapi

    game = find_game_rect()
    if game is None:
        x, y, w, h = winapi.primary_screen_rect()
        game = Rect(x, y, w, h)
    return layout_for(game, zone_cfg)
