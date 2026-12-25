# DoseDiff

**Did the translation keep the dose?** DoseDiff compares a medical text with its translation and reports doses, units and numbers that changed. It reads English, Persian (فارسی) and Italian, runs offline and has no dependencies.

```text
$ dosediff en.txt it.txt --to it
1: value_changed: 1 mg ('1.000 mg') became 1000 mg ('1.000 mg'), a 1000-fold difference. Check the thousands and decimal marks
1 of 1 pairs have findings.
```

Both files say `1.000 mg`. An English reader sees one milligram. An Italian reader sees a thousand.

## Why a digit check is not enough

| Written | Means |
| --- | --- |
| `1.000` in English, `1.000` in Italian | 1 and 1000 |
| `۰/۵ میلی‌گرم` | 0.5 mg. Persian often uses a slash as the decimal mark |
| `۱۴ روی ۹ سانتی‌متر جیوه` | 140/90 mmHg, as blood pressure is often said in Iran |
| `یک ساعت و نیم`, `un'ora e mezza` | 90 minutes |
| `هفتهٔ بیست‌وهشتم`, `28ª settimana` | 28 weeks |
| `50 هزار واحد`, `50mila unità` | 50,000 units |
| `.5 mg` | 0.5 mg, not 5 mg |

DoseDiff turns each quantity into a number and a unit, then compares the two lists. 1 g equals 1000 mg, and 90 minutes equals an hour and a half. It also compares how often: `once a week` that became `una volta al giorno` is reported, and so is `mL/h` that became `mL/min`.

## Install

Python 3.10 or newer.

```sh
pip install git+https://github.com/sam34makes/dosediff
```

## Use

```sh
dosediff en.txt fa.txt --to fa                         # two files
dosediff --pairs data/round2.jsonl                     # many pairs, one JSON object per line
dosediff --pairs pairs.jsonl --ignore 112,115,118      # local emergency numbers may differ
dosediff --pairs pairs.jsonl --json > report.jsonl
```

Exit codes are 0 for no findings, 1 for findings and 2 for invalid input, including an empty file, so it can run in CI.

```python
from dosediff import compare

for finding in compare("Take 0.5 mg twice daily.", "روزی دو بار ۵ میلی‌گرم بخورید.", "en", "fa"):
    print(finding.kind, "|", finding.message)
# value_changed | 0.5 mg ('0.5 mg') became 5 mg ('۵ میلی\u200cگرم'), a 10-fold difference
```

| Finding | Meaning |
| --- | --- |
| `value_changed` | Same kind of unit, different amount |
| `unit_changed` | Same number, different unit, or a different period such as per week and per day |
| `unit_dropped` | Only one side states the unit |
| `missing`, `added` | The quantity appears on one side only |

## How well does it work?

Two test sets of 120 pairs each were written by an AI agent that could not see the code. Half of the pairs contain one planted error. The code was frozen before each first run.

| First run on unseen pairs | Errors caught | False alarms on correct translations |
| --- | ---: | ---: |
| Round 1, first version | 60 of 60 | 23 of 60 |
| Round 2, after fixing the causes found in round 1 | 55 of 60 | 4 of 60 |

**Round 2 is the fairest estimate.** The misses it exposed (mm, cm, nights, and weeks that became months) were then fixed, so today's higher scores on these files are no longer a blind test. Run them with `python scripts/evaluate.py data/round2.jsonl`.

These are small, synthetic sets. No independent native speaker has checked them, and real translation errors may look different.

## Compared with other tools

| Tool | What it does | Difference |
| --- | --- | --- |
| [Translate Toolkit `pofilter`](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html) | Its `numbers` test checks that numbers are consistent in translation files, including non-Latin digits | Its page describes no check of units or of decimal and thousands marks |
| [Okapi CheckMate](https://okapiframework.org/wiki/index.php/CheckMate) | Quality checks for many translation file formats, with patterns you write yourself | General purpose. Its page describes no dose or unit check |
| [Duckling](https://github.com/facebookincubator/duckling) | Turns text into structured numbers, durations, volumes and more | Reads one text and does not compare two. For Persian it [lists numerals only](https://github.com/facebookincubator/duckling/blob/main/Duckling/Dimensions/FA.hs) |

They are broader and more mature. DoseDiff does one narrow job: doses in English, Persian and Italian.

## Limits

- **It compares quantities, not meaning.** If two drugs swap doses, both lists still match. It does not read drug names, negation or instructions.
- Latin abbreviations such as BID and TID are not read, nor are powers such as 10⁶, or signs such as `<` and `>`.
- A dropped "daily" or "once" is not reported on its own, because translations often say it another way. A dropped "weekly" is.
- A unit it does not know, such as mEq, is ignored and only the number is compared.
- Clock times are skipped, so an appointment that moved from 9:00 to 10:00 is not reported.
- A number word counts only next to a known unit. Number words stop at 999, apart from thousands.
- A temperature without a unit, normal in Italian (`38,5 di febbre`), is reported as `unit_dropped`.
- **No findings does not mean the translation is safe.** This is a proofreading aid for translators, testers and people who evaluate AI translations. It is not a medical device, and a qualified person must check anything a patient will use.

## Contributing

The most useful report is a sentence it reads wrongly, with the correct quantities. Never include real patient text. See [CONTRIBUTING.md](CONTRIBUTING.md).

## About

Made by [Amir Hashemi](https://github.com/sam34makes), a medical student and native Persian speaker. Built with AI coding tools, which also wrote the test pairs. [MIT licence](LICENSE).

---

**فارسی:** DoseDiff متن پزشکی و ترجمه‌اش را مقایسه می‌کند و می‌گوید کدام دوز، واحد یا عدد عوض شده است. فقط ابزار کمکی برای بازبینی است و جای بررسی فرد متخصص را نمی‌گیرد.

**Italiano:** DoseDiff confronta un testo medico con la sua traduzione e segnala dosi, unità e numeri cambiati. È un aiuto alla revisione e non sostituisce il controllo di una persona qualificata.
