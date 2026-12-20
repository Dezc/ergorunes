"""Emplacements : dossier de l'appli (config.json) et dossier de données (journal, cache)."""

import os
import sys
from pathlib import Path

# Exécutable (PyInstaller) : config.json à côté de l'exe ; sinon racine du dépôt.
FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
CONFIG_FILE = APP_DIR / "config.json"
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ErgoRunes"
LOG_FILE = DATA_DIR / "ergorunes.log"
PRICES_FILE = DATA_DIR / "prices.json"


def ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR
