import pytest

from ergorunes.parsing import parse_line


@pytest.mark.parametrize(
    "text, qty, name",
    [
        ("IX Olroth's Saga", 1, "Olroth's Saga"),
        ("1x Uhtred's Saga", 1, "Uhtred's Saga"),
        ("3x Artificer's Orb", 3, "Artificer's Orb"),
        ("lx Greater Robust Rune", 1, "Greater Robust Rune"),
        ("|x Greater Adept Rune", 1, "Greater Adept Rune"),
        ("ix Vorana's Saga", 1, "Vorana's Saga"),
        ("1X Medved's Saga", 1, "Medved's Saga"),
        ("1 x Medved's Saga", 1, "Medved's Saga"),
        ("1O x Artificer's Orb", 10, "Artificer's Orb"),
        ("IOx Artificer's Orb", 10, "Artificer's Orb"),
        ("2× Artificer's Orb", 2, "Artificer's Orb"),
        ("  12x Artificer's Orb  ", 12, "Artificer's Orb"),
    ],
)
def test_quantite_corrigee(text, qty, name):
    p = parse_line(text)
    assert p is not None and p.has_qty
    assert (p.qty, p.name) == (qty, name)


@pytest.mark.parametrize("text", ["Olroth's Saga", "Orb of Chance", "o"])
def test_sans_quantite(text):
    p = parse_line(text)
    assert p is not None and not p.has_qty and p.qty == 1 and p.name == text


def test_vide():
    assert parse_line("") is None
    assert parse_line("   ") is None
