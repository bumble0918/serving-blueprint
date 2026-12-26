"""Unified release gate supporting flexible standalone, integrated, and graduation targets."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median
import sys
from typing import Any

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evidence import check_artifact_identity, load_spec, number, read_json, sha256, verified_artifacts
from validation.accuracy.run_accuracy import check_accuracy
from validation.performance.compare_performance import compare
from validation.serving.behavior_evidence import check_behavior
from validation.targets import (
    compare_graduation_performance,
    inspect_standalone_package,
    resolve_release_identity,
    resolve_target_config,
)


def check_serving_probes(serving: dict[str, Any], required: set[str], *, require_cli_flags: bool = True) -> None:
    """Validate runtime serving report with no duplicate, skipped, or failed checks."""
    metadata = serving["metadata"]
    if serving.get("status") != "passed":
        raise ValueError("Serving validation report did not pass")
    if metadata.get("scope") != "runtime" or set(metadata.get("required_features", [])) != required:
        raise ValueError("A passing runtime serving report for the complete required feature set is needed")
    observed: dict[str, str] = {}
    for check in serving["checks"]:
        cid = check["id"]
        cstatus = check["status"]
        if cid in observed:
            raise ValueError(f"Serving report contains duplicate check id: {cid!r}")
        if cstatus == "skipped":
            raise ValueError(f"Serving report contains skipped check: {cid!r}")
        if cstatus != "passed":
            raise ValueError(f"Serving report check did not pass: {cid!r} ({cstatus!r})")
        observed[cid] = cstatus
    base_probes = {"manifest.command", "manifest.features", "runtime.start", "runtime.shutdown"}
    if require_cli_flags:
        base_probes.add("cli.required_flags")
    for feature, probes in (
        ("http", {"http.health", "http.models", "http.chat_completion"}),
        ("sse", {"http.sse"}),
        ("ttft-tpot-observability", {"metrics.endpoint", "metrics.families", "metrics.deltas"}),
    ):
        if feature in required:
            base_probes.update(probes)
    missing = sorted(probe for probe in base_probes if probe not in observed)
    if missing:
        raise ValueError(f"Serving report lacks required successful probes: {missing}")


def check_replay(
    replay_path: Path,
    identity: dict[str, Any],
    spec: dict[str, Any],
    spec_hash: str,
    target_cfg: dict[str, Any],
    expected_package_pair: tuple[str, str | None] | None,
    serving: dict[str, Any],
    package_root: Path | None,
) -> Path:
    """Verify isolated replay directory, checks, identity, and outside-directory artifacts."""
    replay = read_json(replay_path)
    root = Path(replay["service_root"]).resolve()
    if package_root is not None and root == package_root:
        raise ValueError("Serving validation must run from an isolated replay copy")
    if root != Path(serving["metadata"]["service_root"]).resolve():
        raise ValueError("Serving validation service_root differs from replay service_root")
    for parent in (root, *root.parents):
        git_metadata = parent / ".git"
        if git_metadata.is_file() or (git_metadata / "HEAD").is_file():
            raise ValueError("Isolated replay must be outside a source checkout")
    if expected_package_pair is not None and target_cfg["type"] == "standalone_artifact":
        observed = inspect_standalone_package(
            root,
            spec["deployment"]["served_model_name"],
            packaging_profile=target_cfg["packaging_profile"],
            require_pin=target_cfg["require_pin"],
        )
        if observed != expected_package_pair:
            raise ValueError("Isolated replay copy differs from the final package")
    replay_checks = ("generated_requests", "concurrent_requests", "state_continuation", "resources_released")
    if any(replay["checks"].get(check) is not True for check in replay_checks):
        raise ValueError("Independent replay did not cover requests, state and resource release")
    replay_id = replay["identity"]
    if target_cfg["type"] == "standalone_artifact" and "target_type" not in replay_id and "target_type" not in identity:
        if replay_id != identity:
            raise ValueError("replay evidence identity differs from release identity")
    else:
        check_artifact_identity(replay_id, spec_hash, target_type=target_cfg["type"])
        if replay_id != identity:
            raise ValueError("replay evidence identity differs from release identity")
    verified_artifacts(replay["artifacts"], replay_path, outside=(package_root, root))
    return root


def _evaluate_graduation(
    graduation_baseline_path: Path,
    *,
    identity: dict[str, Any],
    spec: dict[str, Any],
    spec_hash: str,
    target_cfg: dict[str, Any],
    has_perf_contract: bool,
    has_acc_contract: bool,
    perf_raw: dict[str, Any] | None,
    cand_accuracy_score: float | None,
) -> dict[str, Any]:
    grad_base = read_json(graduation_baseline_path.resolve())
    base_id = grad_base.get("identity")
    check_artifact_identity(base_id, spec_hash, target_type="standalone_artifact")
    if base_id != identity["baseline"]:
        raise ValueError("graduation baseline identity differs from baseline package")

    limits = target_cfg["graduation_thresholds"]
    checks: list[dict[str, Any]] = []

    if has_acc_contract:
        raw_base_acc = grad_base.get("accuracy")
        if not isinstance(raw_base_acc, dict):
            raise ValueError("graduation_compare requires authenticated baseline.accuracy evidence")
        base_acc = check_accuracy(raw_base_acc, spec, spec_hash)
        if base_acc["identity"] != identity["baseline"]:
            raise ValueError("graduation baseline accuracy identity differs from baseline package")
        drop = base_acc["score_percent"] - number(cand_accuracy_score, "candidate.accuracy_score_percent", maximum=100)
        max_drop = limits["max_accuracy_drop_percent"]
        checks.append({
            "metric": "accuracy_score_percent",
            "baseline": base_acc["score_percent"],
            "candidate": cand_accuracy_score,
            "drop": round(drop, 6),
            "max_drop": max_drop,
            "passed": drop <= max_drop,
        })

    if has_perf_contract:
        assert perf_raw is not None
        raw_base_perf = grad_base.get("performance")
        if not isinstance(raw_base_perf, dict):
            raise ValueError("graduation_compare requires authenticated baseline.performance evidence")
        check_artifact_identity(raw_base_perf.get("identity"), spec_hash, target_type="standalone_artifact")
        if raw_base_perf["identity"] != identity["baseline"]:
            raise ValueError("graduation baseline performance identity differs from baseline package")
        cand_perf = perf_raw["candidate"]
        base_wl = raw_base_perf.get("workload_sha256")
        if not base_wl or base_wl != cand_perf.get("workload_sha256"):
            raise ValueError("graduation baseline workload_sha256 differs from candidate performance")
        perf_cmp = compare_graduation_performance(
            raw_base_perf, cand_perf, spec, max_slowdown=limits["max_slowdown"],
        )
        checks.extend(perf_cmp["checks"])

    if not checks:
        raise ValueError("graduation_compare requires accuracy or performance contract in spec")
    return {"passed": all(item["passed"] for item in checks), "checks": checks}


def guard_output_path(args: argparse.Namespace) -> Path:
    """Refuse to write output inside package/replay dirs or over any input file."""
    output = args.output.resolve()
    if args.package is not None and output.is_relative_to(args.package.resolve()):
        raise ValueError(f"Output must be outside the production package: {output}")
    input_names = (
        "spec", "serving", "performance", "accuracy", "replay",
        "target_descriptor", "graduation_baseline",
    )
    input_paths = [
        getattr(args, name).resolve()
        for name in input_names
        if hasattr(args, name) and getattr(args, name) is not None
    ]
    if output in input_paths:
        raise ValueError(f"Output duplicates an input file: {output}")
    if getattr(args, "replay", None) is not None:
        try:
            replay_root = Path(read_json(args.replay)["service_root"]).resolve()
        except (OSError, ValueError, KeyError, TypeError):
            replay_root = None
        if replay_root is not None and output.is_relative_to(replay_root):
            raise ValueError(f"Output must be outside the isolated replay package: {output}")
    elif getattr(args, "serving", None) is not None:
        try:
            service_root = Path(read_json(args.serving)["metadata"]["service_root"]).resolve()
        except (OSError, ValueError, KeyError, TypeError):
            service_root = None
        if service_root is not None and output.is_relative_to(service_root):
            raise ValueError(f"Output must be outside the served directory: {output}")
    return output


def validate_release(
    spec_path: Path,
    *,
    serving_path: Path,
    performance_path: Path | None = None,
    accuracy_path: Path | None = None,
    replay_path: Path | None = None,
    package_path: Path | None = None,
    target_descriptor_path: Path | None = None,
    graduation_baseline_path: Path | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Validate final release acceptance for standalone, integrated, or graduation targets."""
    spec_path = Path(spec_path).resolve()
    serving_path = Path(serving_path).resolve()
    spec = load_spec(spec_path)
    spec_hash = sha256(spec_path)
    target = resolve_target_config(spec)
    target_type = target["type"]
    required = set(spec["features"]["required"])

    evidence_paths = [
        path.resolve()
        for path in (serving_path, performance_path, accuracy_path, replay_path, graduation_baseline_path, output_path)
        if path is not None
    ]
    identity, package_root, pkg_pair = resolve_release_identity(
        spec,
        spec_hash,
        target,
        package_path=package_path,
        target_descriptor_path=target_descriptor_path,
        evidence_paths=evidence_paths,
    )
    unverified_boundaries: list[str] = []

    serving = read_json(serving_path)
    check_serving_probes(serving, required, require_cli_flags=target["check_cli_flags"])
    check_artifact_identity(serving["metadata"]["identity"], spec_hash, target_type=target_type)
    if serving["metadata"]["identity"] != identity:
        raise ValueError("serving evidence identity differs from release identity")

    replay_verified = False
    if replay_path is not None:
        replay_root = check_replay(
            replay_path.resolve(), identity, spec, spec_hash, target, pkg_pair, serving, package_root,
        )
        for path in evidence_paths:
            if path.is_relative_to(replay_root):
                raise ValueError(f"Release evidence must be outside the replay package: {path}")
        replay_verified = True
    elif target_type == "standalone_artifact":
        raise ValueError("standalone_artifact release requires --replay")
    else:
        replay_root = Path(serving["metadata"]["service_root"]).resolve()
        unverified_boundaries.append("isolated_replay_not_provided")

    behavior_path = None
    if serving["metadata"].get("behavior_evidence"):
        behavior_path, = verified_artifacts(
            [serving["metadata"]["behavior_evidence"]],
            serving_path,
            outside=(package_root, replay_root),
        )
    if any(check["status"] != "passed" for check in check_behavior(required, behavior_path, identity, replay_root)):
        raise ValueError("Missing passing evidence for required serving behavior")

    metrics_summary: dict[str, Any] = {}
    performance_passed: bool | None = None
    accuracy_passed: bool | None = None
    perf_raw: dict[str, Any] | None = None

    workload = spec.get("workload")
    has_perf_contract = bool(isinstance(workload, dict) and workload.get("performance_cases") and spec.get("performance"))
    if has_perf_contract:
        if performance_path is None:
            raise ValueError("Spec requires performance acceptance (--performance)")
        perf_raw = read_json(performance_path.resolve())
        perf = compare(perf_raw["baseline"], perf_raw["candidate"], spec, spec_hash)
        check_artifact_identity(perf["identity"], spec_hash, target_type=target_type)
        if perf["identity"] != identity:
            raise ValueError("performance evidence identity differs from release identity")
        if not perf["passed"]:
            raise ValueError("Performance acceptance failed")
        performance_passed = True
        for metric in spec["performance"]["required_metrics"]:
            ratios = [
                check["ratio"]
                for case in perf["cases"]
                for check in case["checks"]
                if check.get("metric") == metric
            ]
            if ratios:
                metrics_summary[f"worst_{metric}_ratio"] = max(ratios)
        cand_rounds = {
            (case["id"], case["concurrency"]): case["rounds"]
            for case in perf_raw["candidate"]["cases"]
        }
        perf_summary: dict[str, dict[str, dict[str, float]]] = {}
        for case in sorted(perf["cases"], key=lambda item: (item["id"], item["concurrency"])):
            case_id = case["id"]
            concurrency = case["concurrency"]
            point_metrics: dict[str, float] = {
                f"{check['metric']}_{check['statistic']}_ms": check["candidate"]
                for check in sorted(
                    (item for item in case["checks"] if "metric" in item and "statistic" in item),
                    key=lambda item: (item["metric"], item["statistic"]),
                )
            }
            rounds = cand_rounds[(case_id, concurrency)]
            raw_tps = [round_.get("output_tokens_per_s") for round_ in rounds]
            if all(value is not None for value in raw_tps):
                point_metrics["output_tokens_per_s"] = median(
                    number(value, "output_tokens_per_s", positive=True) for value in raw_tps
                )
            perf_summary.setdefault(case_id, {})[f"c{concurrency}"] = point_metrics
        metrics_summary["performance"] = perf_summary
    else:
        unverified_boundaries.append("performance_not_in_spec")

    has_acc_contract = bool(spec.get("accuracy"))
    if has_acc_contract:
        if accuracy_path is None:
            raise ValueError("Spec requires accuracy acceptance (--accuracy)")
        acc = check_accuracy(read_json(accuracy_path.resolve()), spec, spec_hash)
        check_artifact_identity(acc["identity"], spec_hash, target_type=target_type)
        if acc["identity"] != identity:
            raise ValueError("accuracy evidence identity differs from release identity")
        if not acc["passed"]:
            raise ValueError("Full-split accuracy acceptance failed")
        accuracy_passed = True
        metrics_summary["accuracy_score_percent"] = acc["score_percent"]
    else:
        unverified_boundaries.append("accuracy_not_in_spec")

    graduation_result = None
    if target_type == "graduation_compare":
        if graduation_baseline_path is None:
            raise ValueError("graduation_compare release requires --graduation-baseline")
        graduation_result = _evaluate_graduation(
            graduation_baseline_path,
            identity=identity,
            spec=spec,
            spec_hash=spec_hash,
            target_cfg=target,
            has_perf_contract=has_perf_contract,
            has_acc_contract=has_acc_contract,
            perf_raw=perf_raw,
            cand_accuracy_score=metrics_summary.get("accuracy_score_percent"),
        )
        if not graduation_result["passed"]:
            raise ValueError("Graduation equivalence check failed")

    return {
        "schema": 1,
        "status": "passed",
        "target_type": target_type,
        "packaging_profile": target["packaging_profile"] if target_type != "pypto_serving_integrated" else None,
        "identity": identity,
        "release_accepted": True,
        "isolated_replay_verified": replay_verified,
        "performance_passed": performance_passed,
        "accuracy_passed": accuracy_passed,
        "graduation": graduation_result,
        "metrics": metrics_summary,
        "unverified_boundaries": unverified_boundaries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--serving", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--target-descriptor", type=Path)
    parser.add_argument("--performance", type=Path)
    parser.add_argument("--accuracy", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--graduation-baseline", type=Path)
    args = parser.parse_args()

    try:
        output = guard_output_path(args)
    except ValueError as exc:
        print(f"release_gate failed: {exc}", file=sys.stderr)
        return 2

    try:
        report = validate_release(
            args.spec,
            serving_path=args.serving,
            performance_path=args.performance,
            accuracy_path=args.accuracy,
            replay_path=args.replay,
            package_path=args.package,
            target_descriptor_path=args.target_descriptor,
            graduation_baseline_path=args.graduation_baseline,
            output_path=output,
        )
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        report = {"schema": 1, "status": "failed", "release_accepted": False, "error": str(exc)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    sys.exit(main())
