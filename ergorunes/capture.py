"""Capture de la bande lue, depuis l'écran ou depuis une image (modes dry et demo)."""

from pathlib import Path

from PIL import Image

from .geometry import Layout, Rect, layout_for


def grab_screen(band: Rect) -> Image.Image:
    import mss

    with mss.mss() as sct:
        shot = sct.grab({"left": band.x, "top": band.y, "width": band.w, "height": band.h})
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def load_screen_image(path: Path, scale: float = 1.0) -> Image.Image:
    """Capture d'écran sur disque (coordonnées de l'écran), éventuellement réduite (test d'autres résolutions)."""
    with Image.open(path) as img:
        img = img.convert("RGB")
    if scale != 1.0:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return img


def image_layout(img: Image.Image, zone_cfg="auto") -> Layout:
    """L'image tient lieu d'écran : le jeu occupe toute sa hauteur, depuis (0, 0)."""
    return layout_for(Rect(0, 0, img.width, img.height), zone_cfg)


def crop_band(img: Image.Image, band: Rect) -> Image.Image:
    return img.crop((band.x, band.y, band.right, band.bottom))
