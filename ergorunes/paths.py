"""Emplacements : dossier de l'appli (config.json) et dossier de données (journal, cache)."""

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = APP_DIR / "config.json"
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ErgoRunes"
LOG_FILE = DATA_DIR / "ergorunes.log"
PRICES_FILE = DATA_DIR / "prices.json"


def ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR
