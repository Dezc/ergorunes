import json

import pytest

from ergorunes.config import NINJA_TYPES
from ergorunes.prices import PriceBook, PriceStore, prices_from_responses

from .conftest import NINJA

LEAGUE = "Conquerors of Wraeclast"  # ligue fixée (hors mode auto)


def _responses():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in NINJA.glob("*.json")}


def test_fixtures_couvrent_les_types():
    assert {p.stem for p in NINJA.glob("*.json")} == set(NINJA_TYPES)


def test_prix_en_chaos(book):
    assert book.chaos_per_divine == pytest.approx(25.24)
    # relevé du 20/12 (design)
    assert book.unit_chaos("Uhtred's Saga") == pytest.approx(10.5, abs=0.05)
    assert book.unit_chaos("Olroth's Saga") == pytest.approx(4.5, abs=0.05)
    assert book.unit_chaos("Medved's Saga") == pytest.approx(2.8, abs=0.05)
    assert book.unit_chaos("Vorana's Saga") == pytest.approx(2.0, abs=0.05)
    assert book.unit_chaos("Greater Robust Rune") == pytest.approx(0.45, abs=0.01)
    assert book.unit_chaos("Artificer's Orb") == pytest.approx(0.08, abs=0.005)
    assert book.unit_chaos("Chaos Orb") == pytest.approx(1.0, abs=0.01)
    assert book.unit_chaos("Inexistant") is None
    assert book.prices["Uhtred's Saga"]["type"] == "Ritual"


def test_primaire_chaos():
    data = {"core": {"primary": "chaos", "rates": {"divine": 0.04}}, "items": [{"id": "a", "name": "A"}],
            "lines": [{"id": "a", "primaryValue": 3.0}]}
    prices, rate = prices_from_responses({"X": data})
    assert prices["A"]["chaos"] == 3.0 and rate is None


def test_cache_aller_retour(tmp_path, book):
    path = tmp_path / "prices.json"
    clock = [1_000_000.0]
    store = PriceStore(path, LEAGUE, NINJA_TYPES, fetcher=lambda lg, ty: _responses(), clock=lambda: clock[0])
    assert store.is_stale()
    assert "à jour" in store.refresh()
    again = PriceStore(path, LEAGUE, NINJA_TYPES, clock=lambda: clock[0])
    assert again.load_cache()
    assert again.snapshot().unit_chaos("Uhtred's Saga") == pytest.approx(book.unit_chaos("Uhtred's Saga"))
    assert not again.is_stale()


def test_au_plus_une_fois_par_heure(tmp_path):
    calls = []
    clock = [1_000_000.0]

    def fetcher(league, types):
        calls.append(clock[0])
        return _responses()

    store = PriceStore(tmp_path / "p.json", LEAGUE, NINJA_TYPES, fetcher=fetcher, clock=lambda: clock[0])
    store.refresh()
    clock[0] += 1800
    assert "déjà récents" in store.refresh()
    assert store.refresh_if_stale_async() is None
    clock[0] += 1700  # 58 min 20 s
    store.refresh()
    assert len(calls) == 1
    clock[0] += 200  # 61 min 40 s
    store.refresh()
    assert len(calls) == 2


def test_echec_compte_comme_tentative(tmp_path):
    calls = []
    clock = [1_000_000.0]
    store = PriceStore(tmp_path / "p.json", LEAGUE, NINJA_TYPES,
                       fetcher=lambda lg, ty: calls.append(1) or {}, clock=lambda: clock[0])
    assert "ne répond pas" in store.refresh()
    clock[0] += 600
    store.refresh()
    assert len(calls) == 1
    # la tentative est mémorisée sur disque : un redémarrage ne relance pas poe.ninja
    store2 = PriceStore(tmp_path / "p.json", LEAGUE, NINJA_TYPES,
                        fetcher=lambda lg, ty: calls.append(1) or {}, clock=lambda: clock[0])
    store2.load_cache()
    store2.refresh()
    assert len(calls) == 1


def test_forcer_respecte_le_plancher(tmp_path):
    calls = []
    clock = [1_000_000.0]
    store = PriceStore(tmp_path / "p.json", LEAGUE, NINJA_TYPES,
                       fetcher=lambda lg, ty: calls.append(1) or _responses(), clock=lambda: clock[0])
    store.refresh()
    clock[0] += 60
    store.refresh(force=True)
    assert len(calls) == 1
    clock[0] += 300
    store.refresh(force=True)
    assert len(calls) == 2


def test_type_en_echec_garde_anciens_prix(tmp_path):
    clock = [1_000_000.0]
    full = _responses()
    answers = [full, {k: v for k, v in full.items() if k != "Ritual"}]
    store = PriceStore(tmp_path / "p.json", LEAGUE, NINJA_TYPES, fetcher=lambda lg, ty: answers.pop(0),
                       clock=lambda: clock[0])
    store.refresh()
    clock[0] += 3601
    store.refresh()
    assert store.snapshot().unit_chaos("Uhtred's Saga") is not None


def test_cache_autre_ligue_ignore(tmp_path, book):
    path = tmp_path / "p.json"
    data = PriceBook(book.prices, 1.0, "Standard", 25.0).to_json()
    path.write_text(json.dumps(data), encoding="utf-8")
    store = PriceStore(path, LEAGUE, NINJA_TYPES)
    assert not store.load_cache()
    assert store.is_stale()


def test_ligue_en_cours_depuis_l_index():
    from ergorunes.prices import pick_league

    from .conftest import FIXTURES

    index = json.loads((FIXTURES / "index-state.json").read_text(encoding="utf-8"))
    assert pick_league(index) == "Conquerors of Wraeclast"
    assert pick_league({"economyLeagues": [{"name": "Standard", "hardcore": False}]}) == "Standard"
    assert pick_league({}) is None


def test_ligue_auto(tmp_path):
    clock = [1_000_000.0]
    asked = []

    def fetcher(league, types):
        asked.append(league)
        return _responses()

    finder_calls = []
    store = PriceStore(tmp_path / "p.json", "auto", NINJA_TYPES, fetcher=fetcher, clock=lambda: clock[0],
                       league_finder=lambda: finder_calls.append(1) or "Nouvelle Ligue")
    store.refresh()
    assert asked == ["Nouvelle Ligue"] and store.snapshot().league == "Nouvelle Ligue"
    # au redémarrage, la ligue vient du cache, sans interroger poe.ninja
    again = PriceStore(tmp_path / "p.json", "auto", NINJA_TYPES, league_finder=lambda: 1 / 0)
    assert again.load_cache() and again.league == "Nouvelle Ligue"


def test_ligue_auto_index_en_echec_garde_la_ligue_du_cache(tmp_path):
    clock = [1_000_000.0]
    asked = []
    store = PriceStore(tmp_path / "p.json", "auto", NINJA_TYPES,
                       fetcher=lambda lg, ty: asked.append(lg) or _responses(), clock=lambda: clock[0],
                       league_finder=lambda: "A")
    store.refresh()
    clock[0] += 3601
    store._league_finder = lambda: (_ for _ in ()).throw(OSError("réseau"))
    store.refresh()
    assert asked == ["A", "A"]


def test_ligue_auto_inconnue(tmp_path):
    calls = []
    store = PriceStore(tmp_path / "p.json", "auto", NINJA_TYPES, fetcher=lambda lg, ty: calls.append(1) or {},
                       league_finder=lambda: None)
    assert "Ligue inconnue" in store.refresh()
    assert calls == []
