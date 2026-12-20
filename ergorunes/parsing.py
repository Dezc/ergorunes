"""Lecture d'une ligne OCR du panneau : « <quantité>x <nom> »."""

import re
from dataclasses import dataclass

# Caractères que l'OCR confond avec 1 et 0 dans la quantité.
_DIGIT_FIX = str.maketrans({"I": "1", "i": "1", "l": "1", "L": "1", "|": "1", "!": "1", "O": "0", "o": "0"})

_LINE_RE = re.compile(r"^\s*([0-9IilL|!Oo]{1,3})\s*[xX×]\s*(\S.*?)\s*$")


@dataclass(frozen=True)
class ParsedLine:
    qty: int
    name: str
    has_qty: bool  # la quantité a été lue (sinon 1 par défaut)


def parse_line(text: str) -> ParsedLine | None:
    """« IX Olroth's Saga » -> ParsedLine(1, "Olroth's Saga", True). None si rien d'exploitable."""
    text = (text or "").strip()
    if not text:
        return None
    m = _LINE_RE.match(text)
    if m:
        digits = m.group(1).translate(_DIGIT_FIX)
        if digits.isdigit():
            qty = int(digits)
            return ParsedLine(max(qty, 1), m.group(2), True)
    return ParsedLine(1, text, False)
