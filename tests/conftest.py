from pathlib import Path

import pytest

from ergorunes.prices import PriceBook

FIXTURES = Path(__file__).parent / "fixtures"
CAPTURE = FIXTURES / "runeshape-gauche-1200x1600.png"
NINJA = FIXTURES / "ninja"


@pytest.fixture(scope="session")
def book() -> PriceBook:
    return PriceBook.from_fixture_dir(NINJA, league="Conquerors of Wraeclast")
