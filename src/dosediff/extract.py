"""Find quantities in a text and read each number the way its language writes it."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal

from .units import LANGUAGES, Unit, match_unit
from .words import WORDS, pattern, value_of

_ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
# Same length, so positions still point into the text: direction marks and zero-width spaces
# become spaces, and the Arabic letters some keyboards type become the Persian ones.
CLEAN = str.maketrans(
    dict.fromkeys("\u200b\u200e\u200f\u202a\u202b\u202c\u2066\u2067\u2068\u2069\ufeff", " ")
    | {"ي": "ی", "ك": "ک"}
)
_VULGAR = {"½": Decimal("0.5"), "¼": Decimal("0.25"), "¾": Decimal("0.75")}
_VULGAR |= {"⅓": Decimal(1) / 3, "⅔": Decimal(2) / 3, "⅛": Decimal(1) / 8}
_V = f"[{''.join(_VULGAR)}]"
_D = "[0-9۰-۹٠-٩]"
# The first mark may stand alone: ".5 mg" is half a milligram, not five.
_NUMBER = re.compile(rf"(?<!{_D})(?:(?:(?<![\w.,٫/])[.,٫])?{_D}+(?:[.,٫٬/]{_D}+)*{_V}?|{_V})")
# Skip digits inside names such as B12, COVID-19 or omega-3, unless a dose unit follows.
_IN_NAME = re.compile(r"(?<=[A-Za-z])|(?<=[A-Za-z]-)")
_DOSES = ("mass", "volume", "units", "time")
# Words between two numbers that share the unit after the second, as in "5 to 10 mg".
_DASH = r"\s?[-–—/]\s?"
_RANGE = {
    "en": rf"{_DASH}|\s(?:to|or|and|over)\s",
    "fa": rf"{_DASH}|\s(?:تا|یا|و|الی|روی)\s",
    "it": rf"{_DASH}|\s(?:a|o|e|su|ai|al)\s(?:il\s|i\s|l['’])?",
}
_JOIN = "[\\s\u200c]"
_HALF = {"en": r"\sand\sa\shalf", "fa": rf"{_JOIN}?و{_JOIN}?نیم", "it": r"\se\smezz[oa]"}
_THOUSAND = {"en": r"[\s-]?thousand", "fa": rf"{_JOIN}?هزار", "it": r"\s?mila"}
_PART = {
    "en": r"(?P<half>half)(?:\san?)?|(?P<three>three)[\s-]quarters(?:\sof)?(?:\san?)?"
    r"|(?:an?\s)?(?P<quarter>quarter)(?:\sof)?(?:\san?)?",
    "fa": r"(?P<half>نیم|نصف)|(?P<three>سه)\sربع|(?:(?:یک|یه)\s)?(?P<quarter>ربع)",
    "it": r"(?P<half>mezz(?:[oa]|['’]))|(?P<three>tre)\squarti(?:\sdi|\sd['’])?"
    r"|(?:un\s)?(?P<quarter>quarto)(?:\sdi|\sd['’])?",
}
# "24-hour" and "5-mg" are written with a hyphen in English.
_GAP = re.compile(r"-(?=[A-Za-z])|[ªº]?[\s\u200c]*")
_AFTER_WORD = r"(?:(?<=['’])|-|[\s\u200c]+)"


def _compile(build) -> dict[str, re.Pattern]:
    return {lang: re.compile(build(lang), re.IGNORECASE) for lang in LANGUAGES}


_DIGIT_TAIL = _compile(lambda x: rf"(?P<thousand>{_THOUSAND[x]}(?!\w))?(?P<half>{_HALF[x]}(?!\w))?")
_UNIT_TAIL = _compile(lambda x: rf"{_HALF[x]}(?!\w)")
_PARTS = _compile(lambda x: rf"(?<![\w\u200c])(?:{_PART[x]})(?:{_AFTER_WORD}|(?!\w))")
_WORD_NUMBER = _compile(
    lambda x: (
        rf"(?<![\w\u200c])(?P<word>{pattern(x)})(?P<thousand>{_THOUSAND[x]})?"
        rf"(?P<half>{_HALF[x]})?{_AFTER_WORD}"
    )
)
# Clock times are left out: 18:00 and "six in the evening" need more than arithmetic.
_CLOCK = {
    "en": re.compile(r"\b[0-9]{1,2}:[0-9]{2}\b"),
    "fa": re.compile(
        rf"{_D}{{1,2}}:{_D}{{2}}|(?<=ساعت ){_D}{{1,2}}(?=\s(?:صبح|ظهر|عصر|شب|بعدازظهر|بامداد))"
    ),
    "it": re.compile(
        r"\b[0-9]{1,2}:[0-9]{2}\b|(?<=\balle )[0-9]{1,2}(?:[.][0-9]{2}\b|(?=\sd(?:i|el)\s(?:mattin[oa]|sera|pomeriggio)))"
    ),
}
_UNIT_FIRST_EN = re.compile(r"\b(day|week|month)\s([0-9]+)\b", re.IGNORECASE)
_HALF_BEFORE = re.compile(r"(?:half|quarters?(?: of)?)\s$", re.IGNORECASE)
_ONCE = re.compile(r"\b(once|twice)\b", re.IGNORECASE)
_TIMES, _HOURS = match_unit("times", 0, "en")[0], match_unit("hours", 0, "en")[0]


@dataclass(frozen=True)
class Quantity:
    text: str
    value: Decimal
    unit: Unit | None
    start: int
    word: bool = False
    other_reading: Decimal | None = None

    @property
    def dimension(self) -> str | None:
        return self.unit.dimension if self.unit else None

    @property
    def size(self) -> Decimal:
        """Value in the base unit of its dimension, so 1 g equals 1000 mg."""
        return self.value * self.unit.factor if self.unit else self.value

    def __str__(self) -> str:
        return f"{self.value.normalize():f}" + (f" {self.unit.name}" if self.unit else "")


def _read(raw: str, lang: str) -> list[tuple[Decimal, Decimal | None]]:
    """Return one or more (value, other plausible reading) pairs for a number token."""
    if raw[0] in ".,٫":
        return (
            [(Decimal("0." + raw[1:].translate(_ASCII)), None)]
            if raw[1:].isdigit()
            else _read(raw[1:], lang)
        )
    if raw[-1] in _VULGAR:
        return [(Decimal(raw[:-1].translate(_ASCII) or 0) + _VULGAR[raw[-1]], None)]
    persian = not raw[0].isascii()
    text = raw.translate(_ASCII)
    if "/" in text:
        parts = text.split("/")
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            a, b = map(int, parts)
            fraction = Decimal(a) / b if b else None
            if persian and not (a >= 60 and b >= 30):
                # Persian handwriting and prescriptions use a slash as the decimal mark.
                small = 0 < a < b <= 10
                return [(Decimal(f"{a}.{parts[1]}"), fraction if small else None)]
            if 0 < a < b <= 10:
                return [(fraction, None)]
        return [pair for part in parts for pair in _read(part, lang)]
    if "٫" in text or "٬" in text:
        return [(Decimal(text.replace("٬", "").replace(",", "").replace("٫", ".")), None)]
    marks = {c for c in text if c in ".,"}
    if not marks:
        return [(Decimal(text), None)]
    decimal, group = (",", ".") if lang == "it" else (".", ",")
    if len(marks) == 2:
        # The last mark is the decimal one, whatever the language.
        last = max(marks, key=text.rfind)
        first = (marks - {last}).pop()
        return [(Decimal(text.replace(first, "").replace(last, ".")), None)]
    mark = marks.pop()
    grouped = bool(re.fullmatch(r"[1-9][0-9]{0,2}(?:[.,][0-9]{3})+", text))
    if text.count(mark) > 1:
        # Repeated marks can only group thousands. Otherwise it is a version or date.
        if grouped:
            return [(Decimal(text.replace(mark, "")), None)]
        return [(Decimal(part), None) for part in text.split(mark)]
    as_decimal = Decimal(text.replace(mark, "."))
    if not grouped:
        return [(as_decimal, None)]
    as_thousands = Decimal(text.replace(mark, ""))
    return [(as_thousands, as_decimal) if mark == group else (as_decimal, as_thousands)]


def _unit_first(text: str, found: list[Quantity]) -> list[Quantity]:
    """Persian names a week or day unit first: هفتهٔ ۳۳, روز سوم."""
    expression = (
        r"(?<![\u0621-\u06cc])(هفته|روز|ماه|سال)(?:\u0654|\u200cی|ی)?\s"
        rf"({_D}+|{pattern('fa')})(?![\u0621-\u06cc])"
    )
    for m in re.finditer(expression, text):
        unit = match_unit(m[1], 0, "fa")[0]
        at = m.start(2)
        number = next((q for q in found if q.start == at), None)
        if number and number.unit is None:
            found[found.index(number)] = replace(number, unit=unit)
        elif number is None and not re.match(_D, m[2]):
            found.append(Quantity(m[0], value_of(m[2], "fa"), unit, at, True))
    return found


def has_word(text: str, lang: str, value: Decimal) -> bool:
    """Whether a number word for value appears without a unit, as in "due spruzzi ... e due"."""
    text = text.translate(CLEAN)
    for q in extract(text, lang):
        if q.unit:  # already counted as a quantity of its own
            text = text[: q.start] + "\n" * len(q.text) + text[q.start + len(q.text) :]
    if value == Decimal("0.5"):
        return any(m["half"] for m in _PARTS[lang].finditer(text))
    words = [re.escape(w) for w, v in WORDS[lang].items() if v == value]
    if lang == "en" and value in (1, 2):
        words.append("once" if value == 1 else "twice")
    return bool(words) and bool(re.search(rf"(?i)(?<!\w)(?:{'|'.join(words)})(?!\w)", text))


def extract(text: str, lang: str) -> list[Quantity]:
    """List the quantities in text, in order."""
    if lang not in LANGUAGES:
        raise ValueError(f"unsupported language {lang!r}, use one of {', '.join(LANGUAGES)}")
    text = text.translate(CLEAN)
    found: list[Quantity] = []
    clocks = [m.span() for m in _CLOCK[lang].finditer(text)]

    def add(start, end, value, unit, word=False, other=None):
        """Include a half after the unit: un'ora e mezza, یک ساعت و نیم."""
        half = _UNIT_TAIL[lang].match(text, end) if unit and value % 1 == 0 else None
        if half:
            value, end = value + Decimal("0.5"), half.end()
        found.append(Quantity(text[start:end], value, unit, start, word, other))

    def inside(at):
        return any(q.start <= at < q.start + len(q.text) for q in found)

    for m in _NUMBER.finditer(text):
        if any(start <= m.start() < end for start, end in clocks):
            continue
        readings = _read(m[0], lang)
        tail = _DIGIT_TAIL[lang].match(text, m.end())
        end = tail.end()
        if len(readings) == 1 and end > m.end():
            value = readings[0][0] * (1000 if tail["thousand"] else 1)
            readings = [(value + (Decimal("0.5") if tail["half"] else 0), None)]
        hit = match_unit(text, _GAP.match(text, end).end(), lang)
        unit, end = hit if hit else (None, end)
        if _IN_NAME.match(text, m.start()) and not (unit and unit.dimension.startswith(_DOSES)):
            continue
        for value, other in readings:
            add(m.start(), end, value, unit, False, other)
    for m in _WORD_NUMBER[lang].finditer(text):
        if m["word"].lower() in ("a", "an") and _HALF_BEFORE.search(text, 0, m.start()):
            continue  # the article in "half an hour"
        # Require a unit: "one" and "نه" usually mean something else.
        hit = match_unit(text, m.end(), lang)
        if hit and not inside(m.start()):
            value = value_of(m["word"], lang) * (1000 if m["thousand"] else 1)
            add(m.start(), hit[1], value + (Decimal("0.5") if m["half"] else 0), hit[0], True)
    for m in _PARTS[lang].finditer(text):
        hit = match_unit(text, m.end(), lang)
        if inside(m.start()):
            continue  # the half of "one and a half tablets" is already counted
        value = Decimal("0.5" if m["half"] else "0.75" if m["three"] else "0.25")
        if hit:
            found.append(Quantity(text[m.start() : hit[1]], value, hit[0], m.start(), True))
        elif lang == "fa" and not m["half"]:
            # یک ربع on its own is a quarter of an hour.
            found.append(Quantity(m[0].strip(), value, _HOURS, m.start(), True))
    if lang == "en":
        for m in _UNIT_FIRST_EN.finditer(text):
            i = next((i for i, q in enumerate(found) if q.start == m.start(2)), None)
            if i is not None and found[i].unit is None:
                found[i] = replace(found[i], unit=match_unit(m[1], 0, "en")[0])
        for m in _ONCE.finditer(text):
            value = Decimal(1 if m[1].lower() == "once" else 2)
            found.append(Quantity(m[0], value, _TIMES, m.start(), True))
    if lang == "fa":
        found = _unit_first(text, found)
    found.sort(key=lambda q: q.start)
    # In "5-10 mg" both numbers are milligrams.
    for i in range(len(found) - 2, -1, -1):
        a, b = found[i], found[i + 1]
        between = text[a.start + len(a.text) : b.start]
        if a.unit is None and b.unit and re.fullmatch(_RANGE[lang], between):
            found[i] = replace(a, unit=b.unit)
    return found
