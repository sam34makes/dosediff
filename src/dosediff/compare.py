"""Compare the quantities of a text and its translation."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from .extract import Quantity, extract, has_word


@dataclass(frozen=True)
class Finding:
    kind: str  # value_changed, unit_changed, unit_dropped, missing or added
    source: Quantity | None
    target: Quantity | None

    @property
    def message(self) -> str:
        a, b = self.source, self.target
        if self.kind == "missing":
            return f"{a} ({a.text!r}) is not in the translation"
        if self.kind == "added":
            return f"{b} ({b.text!r}) is not in the source"
        text = f"{a} ({a.text!r}) became {b} ({b.text!r})"
        if self.kind == "value_changed" and a.size and b.size:
            ratio = max(a.size, b.size) / min(a.size, b.size)
            if ratio in (10, 100, 1000):
                text += f", a {ratio.normalize():f}-fold difference"
        if a.other_reading is not None or b.other_reading is not None:
            text += ". Check the thousands and decimal marks"
        return text

    def as_dict(self) -> dict:
        def side(q):
            if q is None:
                return None
            return {
                "text": q.text,
                "value": str(q.value),
                "unit": q.unit.name if q.unit else None,
                "start": q.start,
            }

        return {
            "kind": self.kind,
            "message": self.message,
            "source": side(self.source),
            "target": side(self.target),
        }


def _pair(left: list, right: list, same) -> list[tuple[Quantity, Quantity]]:
    pairs = []
    for a in list(left):
        b = next((b for b in right if same(a, b)), None)
        if b is not None:
            left.remove(a)
            right.remove(b)
            pairs.append((a, b))
    return pairs


def compare(
    source: str,
    target: str,
    source_lang: str,
    target_lang: str,
    ignore: Iterable[int | str | Decimal] = (),
) -> list[Finding]:
    """Return quantities that differ. An empty list means none of the checks found one.

    ignore lists plain numbers that may differ, such as local emergency numbers.
    """
    skip = {Decimal(str(n)) for n in ignore}
    left, right = (
        [q for q in extract(text, lang) if q.unit or q.value not in skip]
        for text, lang in ((source, source_lang), (target, target_lang))
    )
    of, to = list(left), list(right)
    equal = _pair(left, right, lambda a, b: a.dimension == b.dimension and a.size == b.size)
    matched = {(q.dimension, q.size) for pair in equal for q in pair}
    findings = [
        Finding("unit_changed" if a.unit and b.unit else "unit_dropped", a, b)
        for a, b in _pair(
            left,
            right,
            lambda a, b: a.value == b.value and not (a.word and b.word and a.value == 1),
        )
    ]
    findings += [
        Finding("value_changed", a, b)
        for a, b in _pair(left, right, lambda a, b: a.dimension == b.dimension)
    ]

    def explained(q, others, text, lang):
        """A small number may be a word, a repeat, or an article on the other side."""
        if q.unit is None:
            return has_word(text, lang, q.value)
        if (q.dimension, q.size) in matched and has_word(text, lang, q.value):
            return True  # "2 puffs ... 2 puffs" as "due spruzzi ... e due"
        if not q.word:
            return False
        return (
            q.value == 1 or has_word(text, lang, q.value) or any(o.value == q.value for o in others)
        )

    findings += [
        Finding("missing", a, None) for a in left if not explained(a, to, target, target_lang)
    ]
    findings += [
        Finding("added", None, b) for b in right if not explained(b, of, source, source_lang)
    ]
    return sorted(findings, key=lambda f: (f.source or f.target).start)
