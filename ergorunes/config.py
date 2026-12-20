"""Lecture de config.json, complété par les valeurs par défaut."""

import copy
import json
import logging
from pathlib import Path

from .paths import CONFIG_FILE

log = logging.getLogger(__name__)

# Types d'échange de poe.ninja (PoE2) qui renvoient des prix pour la ligue (relevé du 20/12).
NINJA_TYPES = [
    "Currency",
    "Fragments",
    "Runes",
    "Ritual",
    "Expedition",
    "Essences",
    "SoulCores",
    "Idols",
    "UncutGems",
    "LineageSupportGems",
    "Abyss",
    "Delirium",
    "Breach",
    "Verisium",
]

DEFAULTS = {
    "ligue": "Conquerors of Wraeclast",
    # Zone lue, en pixels écran (jeu en 3840x1600 plein écran fenêtré).
    "zone": {"x": 75, "y": 223, "largeur": 735, "hauteur": 805},
    "raccourci": "ctrl+alt+d",
    "duree_affichage_s": 10,
    # Étiquettes de prix à droite des lignes : décalage depuis le bord droit de la zone.
    "etiquettes": {"decalage_x": 14},
    # Tooltip du côté droit, à gauche de la liste des objectifs de map : distance au bord droit
    # de l'écran et position du haut (pixels écran).
    "tooltip": {"marge_droite": 540, "haut": 560},
    # Rapprochement OCR -> noms poe.ninja (0 à 1).
    "seuil_rapprochement": 0.8,
    "types_ninja": NINJA_TYPES,
}

# Plancher imposé : poe.ninja au plus une fois par heure (non réglable).
MIN_REFRESH_S = 3600


def _merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in extra.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(path: Path = CONFIG_FILE) -> dict:
    """Charge config.json (créé avec les valeurs par défaut s'il manque)."""
    if not path.exists():
        try:
            path.write_text(json.dumps(DEFAULTS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError:
            log.exception("Impossible d'écrire %s", path)
        return copy.deepcopy(DEFAULTS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log.exception("config.json illisible, valeurs par défaut utilisées")
        return copy.deepcopy(DEFAULTS)
    return _merge(DEFAULTS, data)
