#!/usr/bin/env python3
"""Check the required fields of a cross-layer trace manifest."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    args = parser.parse_args()
    data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    required = ["window", "rank_map", "clock_domain", "request_batch_invocation_map", "capture_loss", "cleanup"]
    missing = [key for key in required if key not in data]
    result = {"missing": missing, "analysis_ready": not missing}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if missing:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
