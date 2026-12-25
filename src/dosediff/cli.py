"""Command line for one pair of files or a JSON Lines file of pairs."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .compare import compare
from .units import LANGUAGES

FIELDS = ("source", "target", "source_lang", "target_lang")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dosediff",
        description="Find doses, units and numbers that changed in a translation.",
        epilog="Exit codes: 0 no findings, 1 findings, 2 invalid input.",
    )
    parser.add_argument("files", nargs="*", type=Path, help="source and translation text files")
    parser.add_argument("--from", dest="source_lang", choices=LANGUAGES, default="en")
    parser.add_argument("--to", dest="target_lang", choices=LANGUAGES)
    parser.add_argument("--pairs", type=Path, help=f"JSON Lines with {', '.join(FIELDS)}")
    parser.add_argument(
        "--ignore", default="", help="plain numbers that may differ, as 112,115,118"
    )
    parser.add_argument("--json", action="store_true", help="print one JSON object per pair")
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def _pairs(args) -> list[dict]:
    if args.pairs:
        if args.files:
            raise ValueError("use either two files or --pairs")
        rows = []
        for n, line in enumerate(args.pairs.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in FIELDS):
                raise ValueError(f"line {n}: expected text fields {', '.join(FIELDS)}")
            if not (row["source"].strip() and row["target"].strip()):
                raise ValueError(f"line {n}: the source or the translation is empty")
            rows.append({"id": str(row.get("id", n)), **{k: row[k] for k in FIELDS}})
        if not rows:
            raise ValueError(f"{args.pairs} has no pairs")
        return rows
    if len(args.files) != 2 or not args.target_lang:
        raise ValueError("give a source file, a translation file and --to")
    source, target = (path.read_text(encoding="utf-8-sig") for path in args.files)
    for path, text in zip(args.files, (source, target), strict=True):
        if not text.strip():
            raise ValueError(f"{path} is empty")
    values = (source, target, args.source_lang, args.target_lang)
    return [{"id": "1", **dict(zip(FIELDS, values, strict=True))}]


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        ignore = [Decimal(n.strip()) for n in args.ignore.split(",") if n.strip()]
        results = [
            (row["id"], compare(*(row[k] for k in FIELDS), ignore=ignore)) for row in _pairs(args)
        ]
    except InvalidOperation:
        print("dosediff: --ignore takes comma-separated numbers", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"dosediff: {exc}", file=sys.stderr)
        return 2
    for key, findings in results:
        if args.json:
            row = {"id": key, "findings": [f.as_dict() for f in findings]}
            print(json.dumps(row, ensure_ascii=False))
        else:
            for f in findings:
                print(f"{key}: {f.kind}: {f.message}")
    flagged = sum(bool(findings) for _, findings in results)
    if not args.json:
        print(f"{flagged} of {len(results)} pairs have findings.")
    return int(flagged > 0)


if __name__ == "__main__":
    raise SystemExit(main())
