import pytest

from ergorunes.matching import NameMatcher, normalize


@pytest.fixture(scope="module")
def matcher(book):
    return NameMatcher(book.names(), cutoff=0.8)


def test_normalize():
    assert normalize("Olroth’s  Saga") == "olroths saga"
    assert normalize("Thaumaturgic Flux (Level 13)") == "thaumaturgic flux level 13"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Olroth's Saga", "Olroth's Saga"),
        ("Olroth’s Saga", "Olroth's Saga"),
        ("Olroths Saga", "Olroth's Saga"),
        ("Uhtred s Saga", "Uhtred's Saga"),
        ("Uhtrcd's Saga", "Uhtred's Saga"),
        ("Artificer's 0rb", "Artificer's Orb"),
        ("Greater Robust Rune", "Greater Robust Rune"),
        ("Greater Robusl Rune", "Greater Robust Rune"),
        ("Greater Resolve Rune", "Greater Resolve Rune"),
        ("Greater Adept Rune", "Greater Adept Rune"),
    ],
)
def test_rapprochement(matcher, text, expected):
    name, score = matcher.match(text)
    assert name == expected, (text, name, score)


def test_greater_pas_confondu_avec_lesser(matcher, book):
    assert "Lesser Robust Rune" in book.prices or "Robust Rune" in book.prices
    assert matcher.match("Greater Robust Rune")[0] == "Greater Robust Rune"


@pytest.mark.parametrize("text", ["o", "Ix", "Runeshape Combinations", "zzzz qqqq"])
def test_bruit_rejete(matcher, text):
    assert matcher.match(text)[0] is None
