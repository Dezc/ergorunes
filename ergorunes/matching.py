"""Rapprochement d'un nom lu par l'OCR avec les noms connus de poe.ninja."""

import difflib
import re
import unicodedata

_APOS_RE = re.compile(r"['’‘`´]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")
_SPACES_RE = re.compile(r"\s+")


def normalize(name: str) -> str:
    """Minuscules, sans accents ni apostrophes ni ponctuation, espaces simples."""
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = _APOS_RE.sub("", s)
    s = _NON_ALNUM_RE.sub(" ", s)
    return _SPACES_RE.sub(" ", s).strip()


class NameMatcher:
    def __init__(self, names, cutoff: float = 0.8):
        self.cutoff = cutoff
        self._by_norm: dict[str, str] = {}
        for name in names:
            self._by_norm.setdefault(normalize(name), name)
        self._norms = list(self._by_norm)

    def __len__(self) -> int:
        return len(self._by_norm)

    def match(self, text: str) -> tuple[str | None, float]:
        """Renvoie (nom poe.ninja, score) ou (None, meilleur score) sous le seuil."""
        norm = normalize(text)
        if len(norm) < 3:
            return None, 0.0
        exact = self._by_norm.get(norm)
        if exact is not None:
            return exact, 1.0
        best, best_score = None, 0.0
        sm = difflib.SequenceMatcher(autojunk=False)
        sm.set_seq2(norm)
        for cand in self._norms:
            sm.set_seq1(cand)
            if sm.real_quick_ratio() <= best_score or sm.quick_ratio() <= best_score:
                continue
            score = sm.ratio()
            if score > best_score:
                best, best_score = cand, score
        if best is not None and best_score >= self.cutoff:
            return self._by_norm[best], best_score
        return None, best_score
