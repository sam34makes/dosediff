"""How often a dose is given: per hour, daily, weekly."""

from __future__ import annotations

import re
from decimal import Decimal

from .extract import Quantity
from .units import Unit, _unit

_ONCE_A = (
    r"\b(?:once|twice|thrice|times|mcg|mg|g|ml|units?|(?:dose|tablet|pill|capsule|drop|puff"
    r"|sachet|vial|ampoule|teaspoon|tablespoon)s?|patch(?:es)?)\s(?:a|an)\s"
)
# "در ساعت ۸" is "at 8 o'clock" and "در هفته ۲۸" is "in week 28", but "در هفته ۲ بار" is a rate.
_IN = r"در(?!\s\S+\s[0-9۰-۹]+(?![0-9۰-۹]|\s?بار(?!\w)))"
_NIGHT = "night|morning|evening"
# A slash form such as "/h" is part of the dose, so losing it is reported on its own.
_SLASH = {
    "minute": r"min(?:ute|uto)?|دقیقه",
    "hour": r"h|hr|hour|ora|ساعت",
    "day": r"d|day|die|giorno|dì|روز",
    "week": r"wk|week|sett(?:imana)?|هفته",
    "month": r"month|mese|ماه",
    "dose": r"dos[ei]|دوز|نوبت",
}
_WORDS = {
    "en": {
        "minute": rf"\b(?:per|every|each) minute|{_ONCE_A}minute",
        # "8-hourly" and "eight hourly" mean every 8 hours.
        "hour": rf"\b(?:per|every|each) hour|{_ONCE_A}hour|(?<![\d-])(?<!\d )\bhourly",
        "2 days": r"\b(?:every other|alternate|every second) (?:day|night|morning)s?|\bevery (?:2|two) days",
        "day": rf"\b(?:per|every|each) (?:day|{_NIGHT})|{_ONCE_A}(?:day|night)|\b(?:daily|nightly)"
        r"|\b24[\s-]hours?",
        "week": rf"\b(?:per|every|each) week|{_ONCE_A}week|\bweekly",
        "month": rf"\b(?:per|every|each) month|{_ONCE_A}month|\bmonthly",
        "dose": r"\b(?:per|every|each) dose",
    },
    "fa": {
        "minute": rf"\b(?:{_IN}|بر|هر) دقیقه",
        "hour": rf"\b(?:{_IN}|بر|هر) ساعت|\bساعتی",
        "2 days": r"\bروز در میان|\bهر (?:۲|2|دو) روز",
        "day": rf"\b(?:{_IN}|هر) (?:روز|شبانه[\s\u200c]?روز|شب|صبح)|\b(?:روزی|روزانه|شبی)|(?:۲۴|24) ساعت",
        "week": rf"\b(?:{_IN}|هر) هفته|\bهفته[\s\u200c]?ای|\bهفتگی",
        "month": rf"\b(?:{_IN}|هر) ماه|\bماهانه|\bماهیانه|\bماهی(?= (?:یک|دو|سه|[0-9۰-۹]))",
        "dose": rf"\b(?:{_IN}|هر) (?:دوز|نوبت|وعده)",
    },
    "it": {
        "minute": r"\b(?:al|ogni|per) minuto",
        "hour": r"\ball['’]ora|\b(?:ogni|per) ora",
        "2 days": r"\ba giorni alterni|\bogni (?:2|due) giorni|\bun giorno sì e uno no",
        "day": r"\b(?:al|ogni|per) (?:giorno|dì)|\btutti i giorni|\bdie|\b(?:giornalier|quotidian)\w+"
        r"|\bgiornalmente|\bogni (?:sera|notte|mattin[ao])|\btutte le (?:sere|notti|mattine)"
        r"|\b24 ore",
        "week": r"\b(?:a|alla|ogni|per|volt[ae] la) settimana|\btutte le settimane|\bsettimanal\w+",
        "month": r"\b(?:al|ogni|per) mese|\btutti i mesi|\bmensil\w+",
        "dose": r"\b(?:per|ogni|a) dose",
    },
}
_PATTERNS = {
    lang: [
        (
            _unit(f"per {name}", "period"),
            name in ("2 days", "week", "month"),
            re.compile(
                rf"(?P<slash>/\s?(?:{_SLASH.get(name, '(?!)')}))(?!\w)|(?:{words})(?![\w\u0654])",
                re.I,
            ),
        )
        for name, words in table.items()
    ]
    for lang, table in _WORDS.items()
}


def periods(text: str, lang: str) -> dict[Unit, list[tuple[Quantity, bool]]]:
    """List each period, and whether leaving it out is worth reporting on its own."""
    return {
        unit: [
            (Quantity(m[0], Decimal(1), unit, m.start(), True), bool(m["slash"]) or rare)
            for m in pattern.finditer(text)
        ]
        for unit, rare, pattern in _PATTERNS[lang]
        if pattern.search(text)
    }
