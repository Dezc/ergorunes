"""OCR réel de Windows sur la capture du panneau, prix enregistrés."""

from ergorunes.analysis import rank
from ergorunes.app import Reader
from ergorunes.capture import crop_image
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


def test_capture_runeshape(book):
    cfg = DEFAULTS
    entries, info = Reader(cfg).read_image(crop_image(CAPTURE, cfg["zone"]), book)
    assert [(e.qty, e.name) for e in entries] == ATTENDU, info["lignes_ocr"]
    ranked = rank(entries)
    assert ranked[0].name == "Uhtred's Saga"
    assert all(e.total is not None for e in entries)
    totals = [e.total for e in ranked]
    assert totals == sorted(totals, reverse=True)
    # rectangles en coordonnées écran : dans la zone, à droite de la colonne des icônes
    z = cfg["zone"]
    for e in entries:
        assert z["x"] + 300 < e.x + e.w <= z["x"] + z["largeur"]
        assert z["y"] <= e.y <= z["y"] + z["hauteur"]
