import pytest

from ergorunes.winapi import MOD_ALT, MOD_CONTROL, MOD_SHIFT, parse_hotkey


def test_raccourci():
    assert parse_hotkey("ctrl+alt+d") == (MOD_CONTROL | MOD_ALT, ord("D"))
    assert parse_hotkey("Ctrl + Shift + F5") == (MOD_CONTROL | MOD_SHIFT, 0x74)


def test_raccourci_invalide():
    with pytest.raises(ValueError):
        parse_hotkey("ctrl+alt")
    with pytest.raises(ValueError):
        parse_hotkey("ctrl+toto")


def _post_hotkey(thread):
    from ergorunes.winapi import WM_HOTKEY, user32

    assert user32.PostThreadMessageW(thread._tid, WM_HOTKEY, 1, 0)


def test_message_wm_hotkey_declenche_le_rappel():
    """Aucune touche envoyée : on poste WM_HOTKEY au fil du raccourci."""
    import threading

    from ergorunes.winapi import HotkeyThread

    hit = threading.Event()
    t = HotkeyThread("ctrl+alt+shift+f11", hit.set)
    t.start()
    assert t.ready.wait(2) and t.ok
    _post_hotkey(t)
    assert hit.wait(2)
    t.stop()
    t.join(2)
    assert not t.is_alive()


def test_raccourci_pris_puis_libere():
    import threading

    from ergorunes.winapi import ERROR_HOTKEY_ALREADY_REGISTERED, MOD_NOREPEAT, HotkeyThread, user32

    mods, vk = parse_hotkey("ctrl+alt+shift+f10")
    assert user32.RegisterHotKey(None, 42, mods | MOD_NOREPEAT, vk)  # une « autre appli » le tient
    states = []
    got = threading.Event()
    t = HotkeyThread("ctrl+alt+shift+f10", lambda: None, on_state=lambda ok: (states.append(ok), ok and got.set()),
                     retry_s=0.2)
    try:
        t.start()
        assert t.ready.wait(2) and not t.ok
        assert t.error == ERROR_HOTKEY_ALREADY_REGISTERED
    finally:
        user32.UnregisterHotKey(None, 42)
    assert got.wait(3) and t.ok
    assert states == [False, True]
    t.stop()
    t.join(2)
