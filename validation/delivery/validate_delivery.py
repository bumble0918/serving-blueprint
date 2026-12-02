"""Verify the independent production package and recompute its final acceptance."""

import argparse
import json
from pathlib import Path
import re
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from validation.accuracy.run_accuracy import check_accuracy
from scripts.evidence import PRODUCTION_FILES, check_identity, package_digest, read_json, sha256, verified_artifacts
from validation.performance.compare_performance import compare
from validation.serving.behavior_evidence import check_behavior
from scripts.spec import load_spec


def check_package(root, name):
    if root.name != f"pypto-serving-{name}":
        raise ValueError("package directory name differs from deployment.served_model_name")
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        if not path.is_symlink():
            if relative in {"serving", "serving/__pycache__"} and path.is_dir():
                continue
            if relative in PRODUCTION_FILES and path.is_file():
                continue
            if path.parent == root / "serving/__pycache__" and path.suffix == ".pyc" and path.is_file():
                continue
        raise ValueError(f"Unexpected package entry: {relative}")
    digest = package_digest(root)
    if not (root / "run.sh").stat().st_mode & 0o111:
        raise ValueError("package run.sh must be executable")
    pin = (root / "pypto.pin").read_text(encoding="utf-8").strip()
    if not re.fullmatch("[0-9a-f]{40}", pin):
        raise ValueError("pypto.pin must contain one full PyPTO git commit")
    for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        match = re.match(r"[A-Za-z0-9_.-]+", entry)
        if not match or entry[match.end():].lstrip().startswith(("/", "@")):
            raise ValueError("Use named package requirements")
        normalized = re.sub(r"[-_.]+", "-", match[0]).lower()
        if normalized in {"pypto", "simpler", "ptoas", "pto-isa", "pypto-lib", "pypto-serving", "vllm", "vllm-ascend"}:
            raise ValueError(f"Runtime or reference package listed in requirements.txt: {normalized}")
    return digest, pin


def validate(args):
    spec = load_spec(args.spec)
    spec_hash = sha256(args.spec)
    package = args.package.resolve()
    digest, revision = check_package(package, spec["deployment"]["served_model_name"])
    identity = {"spec_sha256": spec_hash, "package_sha256": digest, "pypto_revision": revision}

    paths = {kind: getattr(args, kind).resolve() for kind in ("serving", "performance", "accuracy", "replay")}
    for path in (*paths.values(), args.output.resolve()):
        if path.is_relative_to(package):
            raise ValueError("Delivery evidence must be outside the production package")
    serving = read_json(paths["serving"])
    metadata = serving["metadata"]
    required = set(spec["features"]["required"])
    if serving["status"] != "passed" or metadata["scope"] != "runtime" or set(metadata["required_features"]) != required:
        raise ValueError("A passing runtime serving report for the complete required feature set is needed")
    observed = {check["id"]: check["status"] for check in serving["checks"]}
    base_probes = {"manifest.command", "manifest.features", "cli.required_flags", "runtime.start", "runtime.shutdown"}
    for feature, probes in (
        ("http", {"http.health", "http.models", "http.chat_completion"}),
        ("sse", {"http.sse"}),
        ("ttft-tpot-observability", {"metrics.endpoint", "metrics.families", "metrics.deltas"}),
    ):
        if feature in required:
            base_probes.update(probes)
    if any(observed.get(check) != "passed" for check in base_probes):
        raise ValueError("Serving report lacks required successful probes")

    replay = read_json(paths["replay"])
    root = Path(replay["service_root"]).resolve()
    if root == package or root != Path(metadata["service_root"]).resolve():
        raise ValueError("Serving validation must run from the isolated replay copy")
    for parent in (root, *root.parents):
        git_metadata = parent / ".git"
        if git_metadata.is_file() or (git_metadata / "HEAD").is_file():
            raise ValueError("Isolated replay must be outside a source checkout")
    if check_package(root, spec["deployment"]["served_model_name"]) != (digest, revision):
        raise ValueError("Isolated replay copy differs from the final package")
    if any(path.is_relative_to(root) for path in (*paths.values(), args.output.resolve())):
        raise ValueError("Delivery evidence must be outside the replay package")
    replay_checks = ("generated_requests", "concurrent_requests", "state_continuation", "resources_released")
    if any(replay["checks"].get(check) is not True for check in replay_checks):
        raise ValueError("Independent replay did not cover requests, state and resource release")
    verified_artifacts(replay["artifacts"], paths["replay"], outside=package)
    behavior_path = None
    if metadata.get("behavior_evidence"):
        behavior_path, = verified_artifacts([metadata["behavior_evidence"]], paths["serving"], outside=package)
    if any(check["status"] != "passed" for check in check_behavior(required, behavior_path, identity, root)):
        raise ValueError("Missing passing evidence for required serving behavior")

    performance = read_json(paths["performance"])
    perf = compare(performance["baseline"], performance["candidate"], spec, spec_hash)
    accuracy = check_accuracy(read_json(paths["accuracy"]), spec, spec_hash)
    for name, observed_identity in (
        ("serving", metadata["identity"]), ("performance", perf["identity"]),
        ("accuracy", accuracy["identity"]), ("replay", replay["identity"]),
    ):
        check_identity(observed_identity, spec_hash)
        if observed_identity != identity:
            raise ValueError(f"{name} evidence differs from the final spec, package or PyPTO revision")
    if not perf["passed"] or not accuracy["passed"]:
        raise ValueError("Performance or full-split accuracy acceptance failed")
    latency_ratios = {
        metric: max(check["ratio"] for case in perf["cases"] for check in case["checks"] if check.get("metric") == metric)
        for metric in ("ttft", "tpot")
    }
    return {
        "schema": 1, "status": "passed", "identity": identity,
        "performance_passed": True, "delivery_passed": True, "accuracy_passed": True,
        "worst_ttft_ratio": latency_ratios["ttft"], "worst_tpot_ratio": latency_ratios["tpot"],
        "accuracy_score_percent": accuracy["score_percent"],
        "evidence": {name: {"path": str(path), "sha256": sha256(path)} for name, path in paths.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("package", "spec", "serving", "performance", "accuracy", "replay", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(args.package.resolve()):
        parser.exit(2, "交付检查失败：汇总文件必须位于生产包外\n")
    source_paths = [getattr(args, name).resolve() for name in ("spec", "serving", "performance", "accuracy", "replay")]
    if output in source_paths:
        parser.exit(2, "交付检查失败：汇总文件与输入文件重复\n")
    replay_root = None
    try:
        replay_root = Path(read_json(args.replay)["service_root"]).resolve()
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if replay_root is not None and output.is_relative_to(replay_root):
        parser.exit(2, "交付检查失败：汇总文件必须位于隔离重放包外\n")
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
