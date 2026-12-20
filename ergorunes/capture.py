"""Capture de la zone du panneau, depuis l'écran ou depuis une image (modes dry et demo)."""

from pathlib import Path

from PIL import Image


def zone_box(zone: dict) -> tuple[int, int, int, int]:
    x, y = int(zone["x"]), int(zone["y"])
    return x, y, x + int(zone["largeur"]), y + int(zone["hauteur"])


def grab_screen(zone: dict) -> Image.Image:
    import mss

    x0, y0, x1, y1 = zone_box(zone)
    with mss.mss() as sct:
        shot = sct.grab({"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0})
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def crop_image(path: Path, zone: dict) -> Image.Image:
    """L'image a les coordonnées de l'écran : on y découpe la même zone."""
    with Image.open(path) as img:
        return img.convert("RGB").crop(zone_box(zone))
