from ergorunes.analysis import analyze, best, rank
from ergorunes.fmt import format_chaos
from ergorunes.matching import NameMatcher
from ergorunes.ocr import OcrLine


def _lines(*texts):
    return [OcrLine(t, 10, 30 * i, 200, 24) for i, t in enumerate(texts)]


def test_valeur_et_classement(book):
    lines = _lines("o", "IX Olroth's Saga", "3x Artificer's Orb", "IX Uhtred's Saga", "IX Mystery Thing", "o")
    entries = analyze(lines, NameMatcher(book.names()), book, origin=(75, 223))
    assert [e.label for e in entries] == ["1x Olroth's Saga", "3x Artificer's Orb", "1x Uhtred's Saga", "1x Mystery Thing"]
    orb = entries[1]
    assert orb.total == orb.unit * 3
    assert (orb.x, orb.y) == (85, 223 + 60)
    ranked = rank(entries)
    assert [e.label for e in ranked] == ["1x Uhtred's Saga", "1x Olroth's Saga", "3x Artificer's Orb", "1x Mystery Thing"]
    assert ranked[-1].name is None and ranked[-1].total is None
    assert best(entries).name == "Uhtred's Saga"


def test_colonne_alignee_a_droite(book):
    # lignes du panneau alignées à droite (bord droit 210) ; parasites ailleurs
    lines = [
        OcrLine("IX Olroth's Saga", 60, 0, 150, 24),
        OcrLine("2x Chaos Orb", 600, 30, 120, 24),  # nom connu mais hors colonne (autre interface)
        OcrLine("IX Mystery Thing", 80, 60, 130, 24),  # inconnu, aligné : gardé avec « ? »
        OcrLine("4x Whatever", 10, 90, 100, 24),  # inconnu, non aligné : écarté
        OcrLine("3x Artificer's Orb", 70, 120, 141, 24),
    ]
    entries = analyze(lines, NameMatcher(book.names()), book, column_tol=40)
    assert [e.label for e in entries] == ["1x Olroth's Saga", "1x Mystery Thing", "3x Artificer's Orb"]


def test_sans_nom_reconnu_rien_n_est_garde(book):
    entries = analyze(_lines("IX Mystery Thing", "3x Other"), NameMatcher(book.names()), book, column_tol=40)
    assert entries == []


def test_aucun_prix():
    from ergorunes.prices import PriceBook

    empty = PriceBook(prices={"Uhtred's Saga": {"chaos": None, "type": "Ritual"}})
    entries = analyze(_lines("IX Uhtred's Saga"), NameMatcher(empty.names()), empty)
    assert len(entries) == 1 and entries[0].total is None
    assert best(entries) is None


def test_format_chaos():
    assert format_chaos(10.49) == "10,5 c"
    assert format_chaos(4.0) == "4,0 c"
    assert format_chaos(0.454) == "0,45 c"
    assert format_chaos(0.081) == "0,08 c"
    assert format_chaos(1234.5) == "1\u202f234,5 c"
    assert format_chaos(None) == "?"
