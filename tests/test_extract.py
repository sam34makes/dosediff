from decimal import Decimal

import pytest

from dosediff import Quantity, extract

TABLETS = extract("1 tablet", "en")[0].unit


def read(text, lang):
    return [str(q) for q in extract(text, lang)]


@pytest.mark.parametrize(
    "text,lang,expected",
    [
        ("0.5 mg", "en", ["0.5 mg"]),
        ("1,000 units", "en", ["1000 units"]),
        ("1.000 unità", "it", ["1000 units"]),
        ("1,5 mg", "it", ["1.5 mg"]),
        ("1.234,5 mg", "it", ["1234.5 mg"]),
        ("1,234.5 mg", "en", ["1234.5 mg"]),
        ("۰٫۵ میلی‌گرم", "fa", ["0.5 mg"]),
        ("۰/۵ میلی گرم", "fa", ["0.5 mg"]),
        ("۱٬۰۰۰ واحد", "fa", ["1000 units"]),
        ("٢٫٥ ميلی", "fa", ["2.5"]),
        ("½ tablet", "en", ["0.5 tablets"]),
        ("1½ tablets", "en", ["1.5 tablets"]),
        ("1/2 tablet", "en", ["0.5 tablets"]),
        ("120/80 mmHg", "en", ["120 mmHg", "80 mmHg"]),
        ("۱۲۰/۸۰ میلی‌متر جیوه", "fa", ["120 mmHg", "80 mmHg"]),
        ("5-10 mg", "en", ["5 mg", "10 mg"]),
        ("da 5 a 10 minuti", "it", ["5 minutes", "10 minutes"]),
        ("۵ تا ۱۰ دقیقه", "fa", ["5 minutes", "10 minutes"]),
        ("15 mg/kg", "en", ["15 mg/kg"]),
        ("50 µg", "en", ["50 mcg"]),
        ("۵۰ میکروگرم", "fa", ["50 mcg"]),
        ("24-hour care", "en", ["24 hours"]),
        ("my six-week-old", "en", ["6 weeks"]),
        ("خط ۲۴ ساعته", "fa", ["24 hours"]),
        ("هفتهٔ ۳۳ بارداری", "fa", ["33 weeks"]),
        ("alla 33ª settimana", "it", ["33 weeks"]),
        ("alla settima settimana", "it", ["7 weeks"]),
        ("tra un'ora", "it", ["1 hours"]),
        ("50 هزار واحد", "fa", ["50000 units"]),
        ("50mila unità", "it", ["50000 units"]),
        ("نیم ساعت", "fa", ["0.5 hours"]),
        ("یک ساعت و نیم", "fa", ["1.5 hours"]),
        ("یک ربع", "fa", ["0.25 hours"]),
        ("mezz'ora", "it", ["0.5 hours"]),
        ("un'ora e mezza", "it", ["1.5 hours"]),
        ("un quarto d'ora", "it", ["0.25 hours"]),
        ("half an hour", "en", ["0.5 hours"]),
        ("one and a half tablets", "en", ["1.5 tablets"]),
        ("هفتهٔ بیست‌وهشتم", "fa", ["28 weeks"]),
        ("alla ventiquattresima settimana", "it", ["24 weeks"]),
        ("چهل و پنج میلی‌گرم", "fa", ["45 mg"]),
        ("twenty-five milligrams", "en", ["25 mg"]),
        ("trentotto gradi", "it", ["38 °C"]),
        ("on day 10", "en", ["10 days"]),
        ("fra l'80 e il 90%", "it", ["80 %", "90 %"]),
        ("8 mm and 6 cm", "en", ["8 mm", "6 cm"]),
        ("۶ سانتی‌متر", "fa", ["6 cm"]),
        ("سه شب", "fa", ["3 nights"]),
        ("a second dose", "en", []),
        ("at 18:00", "en", []),
        ("alle 11.25", "it", []),
        ("ساعت ۶ عصر", "fa", []),
        ("هر ۶ ساعت ۱۰ میلی‌لیتر", "fa", ["6 hours", "10 mL"]),
        ("dalle 4 alle 6 compresse", "it", ["4", "6 tablets"]),
        ("twice daily", "en", ["2 times"]),
        ("due volte al giorno", "it", ["2 times"]),
        ("روزی سه بار", "fa", ["3 times"]),
        ("vitamin B12, COVID-19 and omega-3", "en", []),
        ("one of the nurses", "en", []),
        ("نه، نخورید", "fa", []),
        (".5 mg", "en", ["0.5 mg"]),
        ("dose ,5 mg", "it", ["0.5 mg"]),
        ("٫۵ میلی‌گرم", "fa", ["0.5 mg"]),
        ("Lo prenda. 5 giorni", "it", ["5 days"]),
        ("50 MCG", "en", ["50 mcg"]),
        ("5 mM", "en", ["5"]),
        ("80 units/kg", "en", ["80 units/kg"]),
        ("15 mg per kg", "en", ["15 mg/kg"]),
        ("۵ میکروگرم به ازای هر کیلوگرم", "fa", ["5 mcg/kg"]),
        ("75 mg/m²", "it", ["75 mg/m²"]),
        ("500 mg per l'infezione", "it", ["500 mg"]),
        ("125 mg/5 mL", "en", ["125 mg", "5 mL"]),
        ("Warfarin-5 mg q6h", "en", ["5 mg", "6 hours"]),
        ("omega-3 capsules", "en", []),
        ("⅓ tablet", "en", [str(Quantity("", Decimal(1) / 3, TABLETS, 0))]),
        ("5\u200e mg", "en", ["5 mg"]),
        ("۵ ميلي‌گرم", "fa", ["5 mg"]),
    ],
)
def test_reads_each_language(text, lang, expected):
    assert read(text, lang) == expected


def test_same_characters_read_differently_in_english_and_italian():
    english, italian = extract("1.000 mg", "en")[0], extract("1.000 mg", "it")[0]
    assert (english.value, english.other_reading) == (1, 1000)
    assert (italian.value, italian.other_reading) == (1000, 1)
    assert extract("0.125 mg", "en")[0].other_reading is None


def test_decimals_are_exact_and_positions_point_into_the_text():
    text = "Give 0.1 mg, then 0.2 mg."
    a, b = extract(text, "en")
    assert a.value + b.value == Decimal("0.3")
    assert text[b.start :].startswith("0.2 mg")


def test_unknown_language():
    with pytest.raises(ValueError, match="unsupported"):
        extract("5 mg", "de")
