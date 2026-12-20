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
