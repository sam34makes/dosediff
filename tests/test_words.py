import pytest

from dosediff.words import WORDS, value_of


@pytest.mark.parametrize("lang", ["en", "fa", "it"])
def test_every_value_from_1_to_999_has_a_word(lang):
    assert {int(v) for v in WORDS[lang].values()} == set(range(1, 1000))


@pytest.mark.parametrize(
    "word,lang,value",
    [
        ("three hundred and forty-two", "en", 342),
        ("twenty-first", "en", 21),
        ("fortieth", "en", 40),
        ("ventuno", "it", 21),
        ("trentotto", "it", 38),
        ("ventitré", "it", 23),
        ("ventitreesima", "it", 23),
        ("ventiseiesimo", "it", 26),
        ("trecentoquarantadue", "it", 342),
        ("سی و سه", "fa", 33),
        ("سی‌وسوم", "fa", 33),
        ("سیصد و چهل و دو", "fa", 342),
        ("بیستم", "fa", 20),
        ("شیش", "fa", 6),
    ],
)
def test_words(word, lang, value):
    assert value_of(word, lang) == value
