#!/usr/bin/env python3
"""Compare two machine-readable accuracy summaries."""

import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    args = parser.parse_args()
    baseline, candidate = read(args.baseline), read(args.candidate)
    result = {
        "baseline_score_percent": baseline["accuracy_score_percent"],
        "candidate_score_percent": candidate["accuracy_score_percent"],
        "delta_percent": candidate["accuracy_score_percent"] - baseline["accuracy_score_percent"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
