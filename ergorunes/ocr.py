"""OCR de Windows (Windows.Media.Ocr) via pywinrt."""

import asyncio
import logging
import threading
from dataclasses import dataclass

from PIL import Image

log = logging.getLogger(__name__)


class OcrUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class OcrLine:
    text: str
    x: float  # rectangle de la ligne, en pixels de l'image analysée
    y: float
    w: float
    h: float


_local = threading.local()


def _engine():
    """Anglais s'il est installé (noms du jeu en anglais), sinon la langue du profil Windows."""
    eng = getattr(_local, "engine", None)
    if eng is not None:
        return eng
    from winrt.windows.media.ocr import OcrEngine

    eng = None
    for lang in OcrEngine.available_recognizer_languages:
        if lang.language_tag.lower().startswith("en"):
            eng = OcrEngine.try_create_from_language(lang)
            break
    if eng is None:
        eng = OcrEngine.try_create_from_user_profile_languages()
    if eng is None:
        raise OcrUnavailable("Aucune langue OCR Windows installée")
    log.info("OCR Windows, langue %s", eng.recognizer_language.language_tag)
    _local.engine = eng
    return eng


async def _recognize(img: Image.Image):
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter

    rgba = img.convert("RGBA")
    w, h = rgba.size
    writer = DataWriter()
    writer.write_bytes(rgba.tobytes("raw", "BGRA"))
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.BGRA8, w, h, BitmapAlphaMode.PREMULTIPLIED
    )
    return await _engine().recognize_async(bitmap)


def recognize(img: Image.Image, upscale: int = 1) -> list[OcrLine]:
    """Lignes lues dans l'image, avec leur rectangle (coordonnées de l'image d'origine).

    upscale > 1 : l'image est agrandie avant l'OCR (petites résolutions), les rectangles ramenés ensuite.
    """
    if upscale > 1:
        img = img.resize((img.width * upscale, img.height * upscale), Image.LANCZOS)
    result = asyncio.run(_recognize(img))
    lines = []
    for line in result.lines:
        words = list(line.words)
        if not words:
            continue
        rects = [wd.bounding_rect for wd in words]
        x0 = min(r.x for r in rects)
        y0 = min(r.y for r in rects)
        x1 = max(r.x + r.width for r in rects)
        y1 = max(r.y + r.height for r in rects)
        k = float(upscale)
        lines.append(OcrLine(line.text, x0 / k, y0 / k, (x1 - x0) / k, (y1 - y0) / k))
    return lines
