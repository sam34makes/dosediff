import json
from pathlib import Path

import pytest

from dosediff import compare

DATA = Path(__file__).parents[1] / "data"


@pytest.mark.parametrize("name,caught,alarms", [("round1", 60, 1), ("round2", 59, 4)])
def test_scores_do_not_get_worse(name, caught, alarms):
    text = (DATA / f"{name}.jsonl").read_text(encoding="utf-8")
    flagged = {"error": 0, "ok": 0}
    for row in map(json.loads, text.splitlines()):
        findings = compare(row["source"], row["target"], row["source_lang"], row["target_lang"])
        flagged[row["label"]] += bool(findings)
    assert flagged["error"] >= caught
    assert flagged["ok"] <= alarms
