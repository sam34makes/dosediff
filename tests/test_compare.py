import pytest

from dosediff import compare


def kinds(source, target, lang, **options):
    return [f.kind for f in compare(source, target, "en", lang, **options)]


@pytest.mark.parametrize(
    "source,target,lang",
    [
        (
            "Take 0.5 mg twice daily for 7 days.",
            "روزی دو بار ۰٫۵ میلی‌گرم به مدت ۷ روز بخورید.",
            "fa",
        ),
        ("Give 1,000 units.", "Somministrare 1.000 unità.", "it"),
        ("Take 1 g.", "Prendere 1000 mg.", "it"),
        ("Take two tablets every four hours.", "Prenda 2 compresse ogni 4 ore.", "it"),
        ("Come back in a week.", "Torni tra una settimana.", "it"),
        ("Above 140/90 mmHg.", "بالاتر از ۱۴ روی ۹ سانتی‌متر جیوه.", "fa"),
        ("Infuse over 90 minutes.", "طی یک ساعت و نیم انفوزیون شود.", "fa"),
        ("Take half a 5 mg tablet.", "Prenda mezza compressa da 5 mg.", "it"),
        (
            "2 puffs in the morning and 2 puffs at night.",
            "Due spruzzi la mattina e due la sera.",
            "it",
        ),
        ("I have type 2 diabetes.", "من دیابت نوع دو دارم.", "fa"),
        (
            "Brush twice a day.",
            "Lava i denti due volte al giorno. Una delle due volte la sera.",
            "it",
        ),
        ("Take 10 mg once a week.", "Prenda 10 mg una volta la settimana.", "it"),
        ("Take 10 mg once a week.", "هفته‌ای یک بار ۱۰ میلی‌گرم بخورید.", "fa"),
        ("Take 5 mg every other day.", "یک روز در میان ۵ میلی‌گرم بخورید.", "fa"),
        ("Take one tablet every day at 8.", "هر روز در ساعت ۸ یک قرص بخورید.", "fa"),
        ("You are 32 weeks pregnant.", "شما در هفته ۳۲ بارداری هستید.", "fa"),
        ("Maximum 4 g/day.", "حداکثر روزانه ۴ گرم.", "fa"),
        ("Run at 50 mL/h.", "با سرعت ۵۰ میلی‌لیتر در ساعت.", "fa"),
        ("If you miss a tablet, wait.", "Se dimentica la compressa, aspetti.", "it"),
        ("Take 5 mg once a day.", "روزانه ۵ میلی‌گرم بخورید.", "fa"),
    ],
)
def test_faithful_translations_have_no_findings(source, target, lang):
    assert compare(source, target, "en", lang) == []


@pytest.mark.parametrize(
    "source,target,lang,kind",
    [
        ("Take 0.5 mg.", "۵ میلی‌گرم بخورید.", "fa", "value_changed"),
        ("Give 1.000 mg.", "Dare 1.000 mg.", "it", "value_changed"),
        ("Take 50 mcg.", "Prendere 50 mg.", "it", "unit_changed"),
        ("Come back in six weeks.", "Torni fra sei mesi.", "it", "unit_changed"),
        ("The lump measures 8 mm.", "Il nodulo misura 8 cm.", "it", "unit_changed"),
        ("Take 5 mL.", "۵ میلی‌گرم بخورید.", "fa", "unit_changed"),
        ("Fever of 38.5°C.", "Febbre a 38,5.", "it", "unit_dropped"),
        ("Take two tablets.", "Prenda 3 compresse.", "it", "value_changed"),
        ("Take 5 mg for 7 days.", "Prenda 5 mg.", "it", "missing"),
        ("Take 5 mg.", "Prenda 5 mg per 7 giorni.", "it", "added"),
        # A decimal mark without a zero.
        ("Take .5 mg.", "Prenda 5 mg.", "it", "value_changed"),
        ("Take 5 mg.", "٫۵ میلی‌گرم بخورید.", "fa", "value_changed"),
        # Capital letters.
        ("TAKE 50 MCG", "PRENDA 50 MG", "it", "unit_changed"),
        # A dose per kg, per m² or per hour.
        ("Give 80 units/kg.", "Dare 80 unità.", "it", "unit_changed"),
        ("Give 5 mcg/kg.", "۵ میکروگرم تزریق کنید.", "fa", "unit_changed"),
        ("Give 75 mg/m2.", "Dare 75 mg.", "it", "unit_changed"),
        ("Infuse at 50 mL/h.", "Infondere a 50 mL/min.", "it", "unit_changed"),
        ("Infuse at 50 mL/h.", "Infondere 50 mL.", "it", "missing"),
        # How often.
        ("Take 10 mg once a week.", "Prenda 10 mg una volta al giorno.", "it", "unit_changed"),
        ("Take 10 mg once a week.", "روزی یک بار ۱۰ میلی‌گرم بخورید.", "fa", "unit_changed"),
        ("Take 10 mg weekly.", "Prenda 10 mg.", "it", "missing"),
        ("Take 5 mg every other day.", "هر روز ۵ میلی‌گرم بخورید.", "fa", "unit_changed"),
        (
            "Take 10 mg weekly and 5 mg daily.",
            "Prenda 10 mg al giorno e 5 mg al giorno.",
            "it",
            "unit_changed",
        ),
        ("Take 5 mg for one week.", "Prenda 5 mg per un mese.", "it", "unit_changed"),
        # A lost dose is not explained by the same number in "two days".
        (
            "2 tablets in the morning and 2 tablets at night for 2 days.",
            "2 compresse al mattino per due giorni.",
            "it",
            "missing",
        ),
        ("Three tablets for three days.", "Per tre giorni.", "it", "missing"),
        ("Take one tablet daily.", "Prenda ogni giorno.", "it", "missing"),
        # Spoons and other dose forms.
        ("Take one teaspoon.", "Prenda un cucchiaio.", "it", "unit_changed"),
        ("Take two teaspoons.", "سه قاشق چای‌خوری بخورید.", "fa", "value_changed"),
        ("Apply one patch.", "Applichi due cerotti.", "it", "value_changed"),
    ],
)
def test_changed_quantities(source, target, lang, kind):
    assert kinds(source, target, lang) == [kind]


def test_messages_name_tenfold_errors_and_suspicious_marks():
    tenfold = compare("Take 0.5 mg.", "Prenda 5 mg.", "en", "it")[0]
    assert "10-fold" in tenfold.message
    marks = compare("Give 1.000 mg.", "Dare 1.000 mg.", "en", "it")[0]
    assert "1000-fold" in marks.message and "decimal marks" in marks.message


def test_ignore_skips_plain_numbers_but_never_doses():
    call = ("Call for help.", "Chiami il 118.", "it")
    assert kinds(*call) == ["added"]
    assert kinds(*call, ignore=[118]) == []
    assert kinds("Take 5 mg.", "Prenda 118 mg.", "it", ignore=[118]) == ["value_changed"]


def test_two_swapped_doses_with_equal_values_are_not_visible():
    """A documented limit: the tool compares quantities, not what they belong to."""
    source = "Take 5 mg of A and 10 mg of B."
    assert compare(source, "Prenda 10 mg di A e 5 mg di B.", "en", "it") == []
