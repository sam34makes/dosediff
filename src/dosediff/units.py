"""Units for English, Persian and Italian."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import NamedTuple

LANGUAGES = ("en", "fa", "it")


class Unit(NamedTuple):
    name: str
    dimension: str
    factor: Decimal


def _unit(name: str, dimension: str, factor: str = "1") -> Unit:
    return Unit(name, dimension, Decimal(factor))


# A Persian compound may be written joined, spaced or with a zero-width non-joiner.
_J = "[\\s\u200c]*"
_MILLI, _MICRO, _GRAM, _LITRE = f"میلی{_J}", f"میکرو{_J}", "گرم", "لیتر"

# (unit, symbols shared by all languages, English, Persian, Italian).
_TABLE = [
    (
        _unit("mmol/L", "mmol/L"),
        r"mmol\s?/\s?[lL]",
        "",
        rf"{_MILLI}مول\s?(?:/|بر|در)\s?{_LITRE}",
        "",
    ),
    (_unit("mmHg", "pressure"), r"mm\s?Hg", "", rf"{_MILLI}متر{_J}جیوه", r"millimetri di mercurio"),
    # Home blood pressure in Iran is often read in centimetres: ۱۴ روی ۹.
    (_unit("cmHg", "pressure", "10"), r"cm\s?Hg", "", rf"سانتی{_J}متر{_J}جیوه", ""),
    (_unit("mcg", "mass"), r"mcg|[µμ]g|ug", r"micrograms?", rf"{_MICRO}{_GRAM}", r"microgramm[oi]"),
    (_unit("mg", "mass", "1000"), r"mg", r"milligrams?", rf"{_MILLI}{_GRAM}", r"milligramm[oi]"),
    (
        _unit("kg", "mass", "1000000000"),
        r"kg",
        r"kilograms?|kilos?",
        rf"کیلو(?:{_J}{_GRAM})?",
        r"chilogramm[oi]|chil[oi]",
    ),
    (_unit("g", "mass", "1000000"), r"g", r"grams?", _GRAM, r"gramm[oi]"),
    (
        _unit("mL", "volume"),
        r"m[lL]|cc",
        r"millilit(?:er|re)s?",
        rf"{_MILLI}{_LITRE}|سی{_J}سی",
        r"millilitr[oi]",
    ),
    (_unit("L", "volume", "1000"), r"[lL]", r"lit(?:er|re)s?", _LITRE, r"litr[oi]"),
    (
        _unit("units", "units"),
        r"IU|UI",
        r"(?:international )?units?",
        r"واحد(?: بین‌المللی)?",
        r"unità(?: internazionali)?",
    ),
    (
        _unit("mm", "length"),
        r"(?-i:mm|MM)",
        r"millimet(?:er|re)s?",
        rf"{_MILLI}متر",
        r"millimetr[oi]",
    ),
    (
        _unit("cm", "length", "10"),
        r"cm",
        r"centimet(?:er|re)s?",
        rf"سانتی{_J}متر|سانت",
        r"centimetr[oi]",
    ),
    (_unit("nights", "nights"), "", r"nights?", r"شب", r"nott[ei]"),
    (_unit("%", "percent"), r"[%٪]", r"per ?cent", r"درصد", r"per ?cento"),
    (
        _unit("°F", "°F"),
        r"°\s?F",
        r"(?:degrees )?fahrenheit",
        rf"درجه{_J}(?:ی )?فارنهایت",
        r"(?:gradi )?fahrenheit",
    ),
    (
        _unit("°C", "°C"),
        r"°\s?C",
        r"degrees(?: celsius)?|celsius",
        rf"درجه(?:{_J}(?:ی )?(?:سانتی{_J}گراد|سلسیوس))?",
        r"gradi(?: (?:celsius|centigradi))?",
    ),
    (_unit("seconds", "time"), "", r"seconds|secs?", r"ثانیه", r"second[oi]"),
    (_unit("minutes", "time", "60"), "min", r"minutes?|mins?", r"دقیقه", r"minut[oi]"),
    (_unit("hours", "time", "3600"), "h", r"hours?|hrs?", r"ساعت", r"or[ae]"),
    (_unit("days", "time", "86400"), "", r"days?", r"روز|شبانه‌روز", r"giorn(?:o|i|ata|ate)"),
    (_unit("weeks", "time", "604800"), "", r"weeks?", r"هفته", r"settiman[ae]"),
    (_unit("months", "months"), "", r"months?", r"ماه", r"mes[ei]"),
    (_unit("years", "months", "12"), "", r"years?", r"سال", r"ann[oi]"),
    (
        _unit("times", "times"),
        "",
        r"times|(?:divided )?doses?",
        r"بار|دفعه|مرتبه|نوبت|دوز|وعده",
        r"volt[ae]|dos[ei]",
    ),
    (_unit("tablets", "tablets"), "", r"tablets?|pills?", r"قرص", r"compress[ae]|pastigli[ae]"),
    (_unit("capsules", "capsules"), "", r"capsules?", r"کپسول", r"capsul[ae]"),
    (_unit("drops", "drops"), "", r"drops?", r"قطره", r"gocc(?:ia|e)"),
    (
        _unit("teaspoons", "teaspoons"),
        r"tsp",
        r"teaspoon(?:ful)?s?",
        rf"قاشق{_J}چای{_J}خوری",
        r"cucchiain[oi]",
    ),
    (
        _unit("tablespoons", "tablespoons"),
        r"tbsp",
        r"tablespoon(?:ful)?s?",
        rf"قاشق{_J}(?:غذا{_J}خوری|سوپ{_J}خوری)",
        r"cucchia(?:io|i)",
    ),
    (_unit("patches", "patches"), "", r"patch(?:es)?", r"چسب|برچسب", r"cerott[oi]"),
    (_unit("sachets", "sachets"), "", r"sachets?", r"ساشه", r"bustin[ae]"),
    (
        _unit("ampoules", "ampoules"),
        "",
        r"ampoules?|vials?",
        r"آمپول|ویال",
        r"fial[ae]|flaconcin[oi]",
    ),
    (_unit("puffs", "puffs"), "", r"puffs?", r"پاف", r"(?:puff|spruzz[oi]|inalazion[ei])"),
]

# What a dose is divided by. Losing "/kg" changes the dose many times over.
_PER = {
    "en": r"(?:\s?/\s?|\sper\s)",
    "fa": r"\s?(?:/|بر|به ازای هر|در)\s?",
    "it": r"(?:\s?/\s?|\s(?:per|al|pro)\s)",
}
_DIVISORS = {
    "kg": rf"kg|kilo(?:gram)?s?|chil[oi]|chilogramm[oi]|کیلو(?:{_J}{_GRAM})?",
    "m²": r"m(?:2|²|\^2)|square met(?:er|re)|metro quadr(?:at)?o|متر مربع",
    "mL": rf"ml|{_MILLI}{_LITRE}",
    "dL": rf"dl|دسی{_J}{_LITRE}",
    "L": rf"l|lit(?:er|re)|litro|{_LITRE}",
}
_TAILS = {
    lang: re.compile(
        per
        + "(?:"
        + "|".join(f"(?P<d{i}>{names})" for i, names in enumerate(_DIVISORS.values()))
        + r")(?![\wÀ-ÿ'’²])",
        re.IGNORECASE,
    )
    for lang, per in _PER.items()
}

_UNITS = {}
for _i, _lang in enumerate(LANGUAGES):
    _rows = []
    for _u, _symbols, *_names in _TABLE:
        _parts = [
            f"(?i:{_symbols})" if _symbols else "",
            f"(?i:{_names[_i]})" if _names[_i] else "",
        ]
        _body = "|".join(p for p in _parts if p)
        # Persian nouns take short endings, as in ساعته or روزی.
        _end = r"(?:هٔ|ه|ی|\u0654|‌ها|ها|‌ای)?(?![\u0621-\u06cc])" if _lang == "fa" else ""
        _rows.append((_u, re.compile(rf"(?:{_body}){_end}(?![A-Za-zÀ-ÿ])")))
    _UNITS[_lang] = _rows


def match_unit(text: str, pos: int, lang: str) -> tuple[Unit, int] | None:
    """Return the longest unit starting at pos, and where it ends."""
    best = None
    for unit, pattern in _UNITS[lang]:
        found = pattern.match(text, pos)
        if found and (best is None or found.end() > best[1]):
            best = unit, found.end()
    tail = _TAILS[lang].match(text, best[1]) if best else None
    if tail:
        unit, per = best[0], list(_DIVISORS)[int(tail.lastgroup[1:])]
        best = Unit(f"{unit.name}/{per}", f"{unit.dimension}/{per}", unit.factor), tail.end()
    return best
