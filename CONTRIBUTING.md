# Contributing

## Report a misread sentence

Open an issue with the sentence, its language, and the quantities a reader would understand. Invent the text or change every detail. Never post real patient information.

## Change the code

```sh
python -m pip install -e '.[dev]'
pytest
ruff check . && ruff format --check .
```

- Units are in `src/dosediff/units.py`, and number words are in `src/dosediff/words.py`.
- Add a test for the sentence you fixed and one for a nearby sentence that should stay unchanged.
- Hiding a real dose is worse than a false alarm. If a rule could hide one, make it narrower.

Persian and Italian speakers are especially welcome, including for corrections to the pairs in `data/`.
