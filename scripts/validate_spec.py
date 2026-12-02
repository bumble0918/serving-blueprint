#!/usr/bin/env python3
"""Validate required external model, runtime, device, and serving inputs."""

import argparse
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.spec import load_spec, validate_spec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        report = validate_spec(load_spec(args.input), args.input)
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"输入预检失败：{exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
