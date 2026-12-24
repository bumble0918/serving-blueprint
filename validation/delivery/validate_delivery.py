"""Verify the legacy strict 12-file production package and recompute acceptance."""

import argparse
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.evidence import check_identity, load_spec, read_json, sha256, verified_artifacts
from validation.accuracy.run_accuracy import check_accuracy
from validation.performance.compare_performance import compare
from validation.release_gate import check_replay, check_serving_probes, guard_output_path
from validation.serving.behavior_evidence import check_behavior
from validation.targets import check_outside_dirs, inspect_standalone_package


def check_package(root, name):
    return inspect_standalone_package(root, name, packaging_profile="strict_12_file", require_pin=True)


def validate(args):
    spec = load_spec(args.spec)
    spec_hash = sha256(args.spec)
    package = args.package.resolve()
    digest, revision = check_package(package, spec["deployment"]["served_model_name"])
    identity = {"spec_sha256": spec_hash, "package_sha256": digest, "pypto_revision": revision}

    paths = {kind: getattr(args, kind).resolve() for kind in ("serving", "performance", "accuracy", "replay")}
    check_outside_dirs([*paths.values(), args.output.resolve()], package, "production package")

    serving = read_json(paths["serving"])
    metadata = serving["metadata"]
    required = set(spec["features"]["required"])
    check_serving_probes(serving, required, require_cli_flags=True)

    strict_cfg = {
        "type": "standalone_artifact",
        "packaging_profile": "strict_12_file",
        "require_pin": True,
    }
    root = check_replay(
        paths["replay"], identity, spec, spec_hash, strict_cfg, (digest, revision), serving, package,
    )
    check_outside_dirs([*paths.values(), args.output.resolve()], root, "replay package")

    behavior_path = None
    if metadata.get("behavior_evidence"):
        behavior_path, = verified_artifacts(
            [metadata["behavior_evidence"]], paths["serving"], outside=(package, root),
        )
    contract = load_spec(Path(__file__).resolve().parents[2] / "contracts/serving_contract.yaml")
    if any(check["status"] != "passed"
           for check in check_behavior(
               required, behavior_path, identity, root, contract,
               outside=(package, root),
           )):
        raise ValueError("Missing passing evidence for required serving behavior")

    performance = read_json(paths["performance"])
    perf = compare(performance["baseline"], performance["candidate"], spec, spec_hash)
    acc = check_accuracy(read_json(paths["accuracy"]), spec, spec_hash)
    for name, observed_identity in (
        ("serving", metadata["identity"]),
        ("performance", perf["identity"]),
        ("accuracy", acc["identity"]),
    ):
        check_identity(observed_identity, spec_hash)
        if observed_identity != identity:
            raise ValueError(f"{name} evidence differs from the final spec, package or PyPTO revision")
    if not perf["passed"] or not acc["passed"]:
        raise ValueError("Performance or full-split accuracy acceptance failed")

    latency_ratios = {
        metric: max(check["ratio"] for case in perf["cases"] for check in case["checks"] if check.get("metric") == metric)
        for metric in ("ttft", "tpot")
    }
    return {
        "schema": 1, "status": "passed", "identity": identity,
        "performance_passed": True, "delivery_passed": True, "accuracy_passed": True,
        "worst_ttft_ratio": latency_ratios["ttft"], "worst_tpot_ratio": latency_ratios["tpot"],
        "accuracy_score_percent": acc["score_percent"],
        "evidence": {name: {"path": str(path), "sha256": sha256(path)} for name, path in paths.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("package", "spec", "serving", "performance", "accuracy", "replay", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    try:
        output = guard_output_path(args)
    except ValueError as exc:
        parser.exit(2, f"交付检查失败：{exc}\n")
    try:
        report = validate(args)
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        report = {"schema": 1, "status": "failed", "delivery_passed": False, "error": str(exc)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if report["status"] == "failed":
        parser.exit(2, f"交付检查失败：{report['error']}\n")


if __name__ == "__main__":
    main()
