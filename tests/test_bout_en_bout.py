"""OCR réel de Windows sur la capture du panneau, prix enregistrés, à plusieurs résolutions."""

import pytest

from ergorunes.analysis import rank
from ergorunes.app import Reader
from ergorunes.capture import crop_band, image_layout, load_screen_image
from ergorunes.config import DEFAULTS

from .conftest import CAPTURE

ATTENDU = [
    (1, "Olroth's Saga"),
    (1, "Vorana's Saga"),
    (1, "Uhtred's Saga"),
    (1, "Medved's Saga"),
    (3, "Artificer's Orb"),
    (1, "Greater Robust Rune"),
    (1, "Greater Resolve Rune"),
    (1, "Greater Adept Rune"),
]
# Ligne « 1x Olroth's Saga » sur la capture 1600 px : bord droit du texte vers x 795, centre vers y 311.
OLROTH_RIGHT, OLROTH_CY = 795, 311


@pytest.mark.parametrize("echelle", [1.0, 0.9, 0.675], ids=["1600p", "1440p", "1080p"])
def test_capture_runeshape(book, echelle):
    img = load_screen_image(CAPTURE, scale=echelle)
    layout = image_layout(img, DEFAULTS["zone"])
    assert layout.upscale == (2 if echelle == 0.675 else 1)
    entries, info = Reader(DEFAULTS).read_band(crop_band(img, layout.band), layout, book)
    assert [(e.qty, e.name) for e in entries] == ATTENDU, info["lignes_ocr"]
    ranked = rank(entries)
    assert ranked[0].name == "Uhtred's Saga"
    totals = [e.total for e in ranked]
    assert None not in totals and totals == sorted(totals, reverse=True)
    # rectangles en coordonnées écran, à l'échelle de l'image
    olroth = entries[0]
    tol = 12 * echelle
    assert abs(olroth.x + olroth.w - OLROTH_RIGHT * echelle) <= tol
    assert abs(olroth.y + olroth.h / 2 - OLROTH_CY * echelle) <= tol


def test_zone_forcee(book):
    img = load_screen_image(CAPTURE)
    zone = {"x": 75, "y": 223, "largeur": 735, "hauteur": 805}
    layout = image_layout(img, zone)
    assert (layout.band.x, layout.band.y, layout.band.w, layout.band.h) == (75, 223, 735, 805)
    entries, _ = Reader(DEFAULTS).read_band(crop_band(img, layout.band), layout, book)
    assert len(entries) == 8
