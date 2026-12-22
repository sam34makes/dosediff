"""Score DoseDiff on labelled pairs. Usage: python scripts/evaluate.py data/heldout.jsonl"""

import json
import sys
from collections import Counter
from pathlib import Path

from dosediff import compare


def main(path: str) -> None:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x]
    caught, total, wrong = Counter(), Counter(), []
    for row in rows:
        findings = compare(row["source"], row["target"], row["source_lang"], row["target_lang"])
        group = (row["target_lang"], row["error_type"] or "ok")
        total[group] += 1
        caught[group] += bool(findings)
        if bool(findings) != (row["label"] == "error"):
            wrong.append((row, findings))
    print("| Pairs | Persian | Italian |\n|---|---:|---:|")
    for kind in ("tenfold", "value", "unit", "separator", "missing", "added", "ok"):
        cells = (f"{caught[lang, kind]}/{total[lang, kind]}" for lang in ("fa", "it"))
        label = "false alarms on correct translations" if kind == "ok" else f"{kind} errors caught"
        print(f"| {label} | " + " | ".join(cells) + " |")
    print(f"\n{len(wrong)} of {len(rows)} pairs judged wrongly:")
    for row, findings in wrong:
        messages = "; ".join(f.message for f in findings) or "nothing reported"
        print(f"- {row['id']} ({row['error_type'] or 'correct translation'}): {messages}")


if __name__ == "__main__":
    main(sys.argv[1])
