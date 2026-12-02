#!/usr/bin/env python3
"""Validate the complete dataset result against the frozen accuracy contract."""

import argparse
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.evidence import check_identity, integer, nonempty, number, read_json, sha256
from scripts.spec import load_spec


def check_accuracy(summary, spec, spec_hash, *, threshold=None):
    identity = check_identity(summary["identity"], spec_hash)
    accuracy = spec["accuracy"]
    if summary["dataset_config"] != accuracy["dataset_config"] or summary["split"] != accuracy.get("split", "test"):
        raise ValueError("accuracy dataset_config or split differs from spec")
    nonempty(summary["dataset_revision"], "dataset_revision")
    expected = integer(summary["expected_samples"], "expected_samples")
    scored = integer(summary["scored_samples"], "scored_samples", minimum=0)
    errors = integer(summary["request_errors"], "request_errors", minimum=0)
    if scored != expected or errors:
        raise ValueError("accuracy evidence must account for the entire split without request errors")
    score = number(summary["accuracy_score_percent"], "accuracy_score_percent", maximum=100)
    bound = number(accuracy["score_threshold_percent"], "score_threshold_percent", maximum=100)
    if threshold is not None and number(threshold, "threshold", maximum=100) != bound:
        raise ValueError("--threshold differs from spec")
    return {
        "identity": identity, "score_percent": score, "threshold_percent": bound, "passed": score >= bound,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--threshold", type=float)
    args = parser.parse_args()
    try:
        summary = read_json(args.summary)
        result = check_accuracy(summary, load_spec(args.spec), sha256(args.spec), threshold=args.threshold)
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps({**summary, **result}, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
