#!/usr/bin/env python3
"""Validate a normalized benchmark summary against the frozen task contract."""

import argparse
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.evidence import read_json, sha256
from validation.performance.compare_performance import compare
from scripts.spec import load_spec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--max-slowdown", type=float)
    args = parser.parse_args()
    try:
        summary = read_json(args.summary)
        report = compare(summary["baseline"], summary["candidate"], load_spec(args.spec),
                         sha256(args.spec), max_slowdown=args.max_slowdown)
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps({**report, "baseline": summary["baseline"], "candidate": summary["candidate"]},
                     ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
