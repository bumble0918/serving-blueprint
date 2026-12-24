"""Minimal JSONL reader/writer for recording and querying failed optimization boundaries."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evidence import nonempty, read_json

REQUIRED_FIELDS = (
    "context",
    "hypothesis",
    "failure_class",
    "root_cause_signature",
    "reversible_condition",
)


def append_negative_boundary(path: Path, entry: dict[str, Any]) -> dict[str, Any]:
    """Append a structured negative-boundary record to a JSONL ledger."""
    if not isinstance(entry, dict):
        raise ValueError("negative boundary entry must be a JSON object")
    record = {key: nonempty(entry.get(key), key) for key in REQUIRED_FIELDS}
    record["recorded_at"] = entry.get("recorded_at") or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    ledger = Path(path)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def query_negative_boundaries(path: Path, context: str) -> dict[str, list[dict[str, Any]]]:
    """Partition ledger rows into matching context vs. other contexts."""
    target = nonempty(context, "context")
    ledger = Path(path)
    if not ledger.is_file():
        return {"matching": [], "other_context": []}
    matching: list[dict[str, Any]] = []
    other_context: list[dict[str, Any]] = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{ledger}: expected JSON object per line")
        if row.get("context") == target:
            matching.append(row)
        else:
            other_context.append(row)
    return {"matching": matching, "other_context": other_context}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_rec = sub.add_parser("record")
    p_rec.add_argument("--input", required=True, type=Path)
    p_rec.add_argument("--ledger", required=True, type=Path)

    p_qry = sub.add_parser("query")
    p_qry.add_argument("--ledger", required=True, type=Path)
    p_qry.add_argument("--context", required=True)

    args = parser.parse_args()
    try:
        if args.command == "record":
            if args.ledger.resolve() == args.input.resolve():
                raise ValueError("--ledger must not overwrite --input")
            result = append_negative_boundary(args.ledger, read_json(args.input))
        else:
            result = query_negative_boundaries(args.ledger, args.context)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"negative_boundaries failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
