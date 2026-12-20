"""Appels Win32 (ctypes) : DPI, fenêtres sans focus et transparentes aux clics, raccourci global, instance unique."""

import ctypes
import logging
import threading
from ctypes import wintypes

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SW_HIDE = 0
HWND_TOPMOST = wintypes.HWND(-1)
GA_ROOT = 2

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
ERROR_ALREADY_EXISTS = 183

user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.WindowFromPoint.restype = wintypes.HWND
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]


def set_dpi_aware():
    """Coordonnées en pixels physiques (capture, fenêtres) quel que soit le zoom de Windows."""
    try:
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except AttributeError:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        user32.SetProcessDPIAware()


def screen_size() -> tuple[int, int]:
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def primary_screen_rect() -> tuple[int, int, int, int]:
    w, h = screen_size()
    return 0, 0, w, h


GAME_CLASS = "POEWindowClass"
GAME_TITLES = ("Path of Exile 2",)

user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsWindowVisible.argtypes = [wintypes.HWND]


def find_game_window() -> int:
    """Fenêtre de PoE2 (classe POEWindowClass, titre « Path of Exile 2 »), 0 si absente."""
    for title in GAME_TITLES:
        hwnd = user32.FindWindowW(GAME_CLASS, title)
        if hwnd:
            return hwnd
    return user32.FindWindowW(GAME_CLASS, None) or 0


def game_client_rect():
    """Zone cliente du jeu en pixels écran, None si le jeu est absent, caché ou réduit."""
    from .geometry import Rect

    hwnd = find_game_window()
    if not hwnd or user32.IsIconic(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    rc = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rc)) or rc.right <= 0 or rc.bottom <= 0:
        return None
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return Rect(origin.x, origin.y, rc.right, rc.bottom)


def root_hwnd(widget) -> int:
    """Fenêtre Win32 de premier niveau d'un widget tkinter."""
    return user32.GetAncestor(wintypes.HWND(widget.winfo_id()), GA_ROOT)


def make_passive(hwnd) -> None:
    """Fenêtre qui ne prend jamais le focus et laisse passer la souris."""
    style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_NOACTIVATE | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
    style &= ~WS_EX_APPWINDOW
    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)


def ex_style(hwnd) -> int:
    return user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)


def show_passive(hwnd) -> None:
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)


def hide(hwnd) -> None:
    user32.ShowWindow(hwnd, SW_HIDE)


def foreground() -> int:
    return user32.GetForegroundWindow() or 0


def window_at(x: int, y: int) -> int:
    return user32.WindowFromPoint(wintypes.POINT(x, y)) or 0


_mutex = None


def acquire_single_instance(name: str = "Local\\ErgoRunes.instance") -> bool:
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


_MODS = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "maj": MOD_SHIFT, "win": MOD_WIN}


def parse_hotkey(text: str) -> tuple[int, int]:
    """« ctrl+alt+d » -> (modificateurs, code de touche virtuelle)."""
    mods, vk = 0, None
    for part in (p.strip().lower() for p in text.split("+")):
        if part in _MODS:
            mods |= _MODS[part]
        elif len(part) == 1 and part.isalnum():
            vk = ord(part.upper())
        elif part.startswith("f") and part[1:].isdigit() and 1 <= int(part[1:]) <= 24:
            vk = 0x70 + int(part[1:]) - 1
        else:
            raise ValueError(f"Touche inconnue dans le raccourci : {part!r}")
    if vk is None:
        raise ValueError(f"Raccourci sans touche : {text!r}")
    return mods, vk


ERROR_HOTKEY_ALREADY_REGISTERED = 1409


class HotkeyThread(threading.Thread):
    """RegisterHotKey dans un fil avec sa propre boucle de messages.

    Si le raccourci est déjà pris par une autre appli, nouvel essai toutes les `retry_s` secondes :
    il est récupéré dès qu'il se libère, sans redémarrer ErgoRunes.
    """

    def __init__(self, hotkey: str, callback, on_state=None, retry_s: float = 30.0):
        super().__init__(name="ergorunes-raccourci", daemon=True)
        self.mods, self.vk = parse_hotkey(hotkey)
        self.hotkey = hotkey
        self.callback = callback
        self.on_state = on_state  # rappel(ok: bool) au premier échec et à la réussite
        self.retry_s = retry_s
        self.ready = threading.Event()
        self.ok = False
        self.error = 0
        self._halt = threading.Event()
        self._tid = None

    def _state(self, ok: bool):
        if self.on_state:
            try:
                self.on_state(ok)
            except Exception:
                log.exception("Rappel d'état du raccourci")

    def run(self):
        self._tid = kernel32.GetCurrentThreadId()
        failed = False
        while not self._halt.is_set():
            if user32.RegisterHotKey(None, 1, self.mods | MOD_NOREPEAT, self.vk):
                break
            self.error = ctypes.get_last_error()
            if not failed:
                failed = True
                log.error("Raccourci %s indisponible (erreur %d), nouvel essai toutes les %g s",
                          self.hotkey, self.error, self.retry_s)
                self.ready.set()
                self._state(False)
            if self._halt.wait(self.retry_s):
                return
        else:
            return
        self.ok = True
        log.info("Raccourci %s actif", self.hotkey)
        self.ready.set()
        if failed:
            self._state(True)
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    try:
                        self.callback()
                    except Exception:
                        log.exception("Erreur dans le traitement du raccourci")
        finally:
            user32.UnregisterHotKey(None, 1)

    def stop(self):
        self._halt.set()
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
