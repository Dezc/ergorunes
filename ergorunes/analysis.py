"""Lignes OCR -> objets reconnus, valeur en chaos, classement."""

from dataclasses import dataclass

from .matching import NameMatcher
from .ocr import OcrLine
from .parsing import parse_line
from .prices import PriceBook


@dataclass(frozen=True)
class Entry:
    qty: int
    text: str  # nom tel que lu
    name: str | None  # nom poe.ninja reconnu
    unit: float | None  # prix unitaire en chaos
    score: float
    # rectangle de la ligne en coordonnées écran
    x: float
    y: float
    w: float
    h: float

    @property
    def total(self) -> float | None:
        return None if self.unit is None else self.unit * self.qty

    @property
    def label(self) -> str:
        return f"{self.qty}x {self.name or self.text}"

    @property
    def key(self) -> tuple:
        return (self.qty, self.name or self.text)


def analyze(
    lines: list[OcrLine],
    matcher: NameMatcher,
    book: PriceBook,
    origin: tuple[float, float] = (0, 0),
    column_tol: float | None = None,
) -> list[Entry]:
    """Objets lus, dans l'ordre de l'écran (de haut en bas).

    Les lignes du panneau sont alignées à droite : la colonne est donnée par le bord droit médian des
    lignes reconnues, et seules les lignes alignées sur elle (à `column_tol` pixels près) sont gardées.
    Une ligne « <n>x <nom inconnu> » alignée sur la colonne reste, avec « ? ». Sans aucune ligne
    reconnue, rien n'est gardé.
    """
    ox, oy = origin
    candidates = []
    for line in sorted(lines, key=lambda ln: ln.y):
        parsed = parse_line(line.text)
        if parsed is None:
            continue
        name, score = matcher.match(parsed.name)
        if name is None and not (parsed.has_qty and len(parsed.name) >= 3):
            continue  # ni quantité ni nom connu : bruit (« o », icônes, titres)
        candidates.append(
            Entry(
                qty=parsed.qty,
                text=parsed.name,
                name=name,
                unit=book.unit_chaos(name),
                score=score,
                x=line.x + ox,
                y=line.y + oy,
                w=line.w,
                h=line.h,
            )
        )
    known = [e for e in candidates if e.name is not None]
    if not known:
        return []
    if column_tol is None:
        return candidates
    rights = sorted(e.x + e.w for e in known)
    column = rights[len(rights) // 2]
    return [e for e in candidates if abs(e.x + e.w - column) <= column_tol]


def rank(entries: list[Entry]) -> list[Entry]:
    """Valeur décroissante ; objets non reconnus ou sans prix à la fin, dans l'ordre de l'écran."""
    known = [e for e in entries if e.total is not None]
    unknown = [e for e in entries if e.total is None]
    known.sort(key=lambda e: e.total, reverse=True)
    return known + unknown


def best(entries: list[Entry]) -> Entry | None:
    ranked = rank(entries)
    return ranked[0] if ranked and ranked[0].total is not None else None
