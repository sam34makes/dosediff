"""Number words from 1 to 999, with ordinals, for English, Persian and Italian."""

from __future__ import annotations

import re
from decimal import Decimal

_EN = (
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen"
).split()
_EN_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_EN_ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth"}
_EN_ORDINALS |= {"eight": "eighth", "nine": "ninth", "twelve": "twelfth"}

_FA = "یک دو سه چهار پنج شش هفت هشت نه ده یازده دوازده سیزده چهارده پانزده شانزده هفده هجده نوزده"
_FA_TENS = "بیست سی چهل پنجاه شصت هفتاد هشتاد نود".split()
_FA_HUNDREDS = "صد دویست سیصد چهارصد پانصد ششصد هفتصد هشتصد نهصد".split()

_IT = (
    "uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici "
    "quindici sedici diciassette diciotto diciannove"
).split()
_IT_TENS = "venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split()
_IT_ORDINALS = "prim second terz quart quint sest settim ottav non decim".split()


def _english(n: int) -> str:
    if n >= 100:
        rest = f" and {_english(n % 100)}" if n % 100 else ""
        return f"{_EN[n // 100 - 1]} hundred{rest}"
    if n < 20:
        return _EN[n - 1]
    return _EN_TENS[n // 10 - 2] + (f"-{_EN[n % 10 - 1]}" if n % 10 else "")


def _persian(n: int) -> str:
    if n >= 100:
        return _FA_HUNDREDS[n // 100 - 1] + (f" و {_persian(n % 100)}" if n % 100 else "")
    if n < 20:
        return _FA.split()[n - 1]
    return _FA_TENS[n // 10 - 2] + (f" و {_FA.split()[n % 10 - 1]}" if n % 10 else "")


def _italian(n: int) -> str:
    if n >= 100:
        head = "cento" if n < 200 else _IT[n // 100 - 1] + "cento"
        return head + (_italian(n % 100) if n % 100 else "")
    if n < 20:
        return _IT[n - 1]
    tens, unit = _IT_TENS[n // 10 - 2], n % 10
    if unit in (1, 8):
        tens = tens[:-1]
    return tens + (_IT[unit - 1] if unit else "")


def _english_ordinal(word: str) -> str:
    head, cut, last = re.fullmatch(r"(.*?)([ -]?)([a-z]+)", word).groups()
    if last in _EN_ORDINALS:
        last = _EN_ORDINALS[last]
    else:
        last = last[:-1] + "ieth" if last.endswith("y") else last + "th"
    return head + cut + last


def _table() -> dict[str, dict[str, Decimal]]:
    en, fa, it = {}, {}, {}
    for n in range(1, 1000):
        value = Decimal(n)
        word = _english(n)
        for form in (word, _english_ordinal(word)):
            en[form] = en[form.replace("-", " ")] = en[form.replace(" and ", " ")] = value
        word = _persian(n)
        fa[word] = value
        fa[
            "سوم"
            if n == 3
            else word.removesuffix("سه") + "سوم"
            if n % 10 == 3 and n != 13
            else word + "م"
        ] = value
        word = _italian(n)
        it[word] = it[re.sub("tre$", "tré", word)] = value
        stem = (
            _IT_ORDINALS[n - 1] if n <= 10 else word if word.endswith(("tre", "sei")) else word[:-1]
        )
        for end in "oaie":
            it[stem + ("" if n <= 10 else "esim") + end] = value
    # Articles and colloquial spellings.
    en |= {"a": Decimal(1), "an": Decimal(1)}
    fa |= {
        "یه": Decimal(1),
        "اول": Decimal(1),
        "شیش": Decimal(6),
        "چار": Decimal(4),
        "هیجده": Decimal(18),
    }
    it |= dict.fromkeys(("un", "una", "un'", "un’"), Decimal(1))
    # "Second" is also a unit of time in both languages.
    for word in ("second", "secondi"):
        en.pop(word, None)
        it.pop(word, None)
    return {"en": en, "fa": fa, "it": it}


WORDS = _table()


def pattern(lang: str) -> str:
    """An alternation of every number word, longest first."""
    words = sorted(WORDS[lang], key=len, reverse=True)
    if lang == "fa":
        # Compounds may be spaced or joined: بیست و هشت, بیست‌وهشت.
        return "|".join(w.replace(" و ", "[\\s\u200c]?و[\\s\u200c]?") for w in words)
    return "|".join(map(re.escape, words))


def value_of(word: str, lang: str) -> Decimal:
    word = word.lower()
    if lang == "fa" and word not in WORDS["fa"]:
        for spaced in re.finditer("و", word):
            i = spaced.start()
            word_ = (
                f"{word[:i].rstrip(chr(0x200C) + ' ')} و {word[i + 1 :].lstrip(chr(0x200C) + ' ')}"
            )
            if word_ in WORDS["fa"]:
                return WORDS["fa"][word_]
        parts = re.split("[\\s\u200c]?و[\\s\u200c]?", word)
        return WORDS["fa"][" و ".join(parts)]
    return WORDS[lang][word]
