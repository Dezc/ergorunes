"""Icône de la zone de notification (pystray)."""

import logging
import threading

from PIL import Image, ImageDraw

log = logging.getLogger(__name__)


def make_icon_image(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = size // 16
    d.ellipse((m, m, size - m, size - m), fill=(28, 23, 15, 255), outline=(246, 197, 68, 255), width=max(2, size // 16))
    # rune stylisée : losange et barre
    c = size / 2
    r = size * 0.26
    d.polygon([(c, c - r), (c + r * 0.7, c), (c, c + r), (c - r * 0.7, c)], outline=(246, 197, 68, 255), width=max(2, size // 20))
    d.line((c, c - r * 1.2, c, c + r * 1.2), fill=(246, 197, 68, 255), width=max(2, size // 20))
    return img


class Tray:
    def __init__(self, on_refresh, on_force, on_quit):
        import pystray

        menu = pystray.Menu(
            pystray.MenuItem("Rafraîchir les prix", lambda icon, item: on_refresh()),
            pystray.MenuItem("Forcer le rafraîchissement", lambda icon, item: on_force()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quitter", lambda icon, item: on_quit()),
        )
        self.icon = pystray.Icon("ErgoRunes", make_icon_image(), "ErgoRunes", menu)
        self._thread = threading.Thread(target=self.icon.run, name="ergorunes-icone", daemon=True)

    def start(self):
        self._thread.start()

    def set_title(self, text: str):
        try:
            self.icon.title = text[:120]
        except Exception:
            log.debug("Titre de l'icône non mis à jour", exc_info=True)

    def notify(self, text: str):
        try:
            self.icon.notify(text, "ErgoRunes")
        except Exception:
            log.debug("Notification impossible", exc_info=True)

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass
