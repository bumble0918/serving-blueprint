#!/usr/bin/env python3
"""Compare normalized, matching online benchmark results against a task spec."""

import argparse
import json
from pathlib import Path
import re
from statistics import median
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.evidence import check_identity, integer, nonempty, number, read_json, sha256
from scripts.spec import SLO_METRICS, load_spec, performance_points


def summarize(run, spec, required_values):
    workload = spec["workload"]
    points = performance_points(spec)
    if run.get("profiling_enabled") is not False:
        raise ValueError("performance results must explicitly disable profiling")
    if not isinstance(run.get("cases"), list):
        raise ValueError("performance evidence requires cases")
    results = {}
    for case in run["cases"]:
        key = (nonempty(case["id"], "case.id"), integer(case["concurrency"], "case.concurrency"))
        if key in results or key not in points:
            raise ValueError(f"Duplicate or unexpected benchmark point: {key}")
        if (case["prompt_tokens"], case["output_tokens"]) != points[key]:
            raise ValueError(f"{key}: token budget differs from spec")
        rounds = case["rounds"]
        if len(rounds) != workload["repetitions"]:
            raise ValueError(f"{key}: repetition count differs from spec")
        samples = {value: [] for value in required_values}
        for round_ in rounds:
            completed = integer(round_["successful_requests"], "successful_requests", minimum=0)
            failures = integer(round_["failed_requests"], "failed_requests", minimum=0)
            if failures or completed != workload["requests_per_point"]:
                raise ValueError(f"{key}: incomplete or failed requests")
            if integer(round_["warmup_requests"], "warmup_requests", minimum=0) != workload["warmup_requests"]:
                raise ValueError(f"{key}: warmup count differs from spec")
            for metric, statistic in samples:
                value = round_[metric]
                if statistic is not None:
                    value = value[statistic]
                samples[metric, statistic].append(number(value, metric, positive=True))
        results[key] = {value: median(samples[value]) for value in samples}
    if results.keys() != points.keys():
        raise ValueError(f"Missing benchmark points: {sorted(points.keys() - results.keys())}")
    return results


def compare(baseline, candidate, spec, spec_hash, *, max_slowdown=None):
    check_identity(baseline["identity"], spec_hash, require_package=False)
    identity = check_identity(candidate["identity"], spec_hash)
    workload = nonempty(baseline["workload_sha256"], "baseline.workload_sha256")
    if not re.fullmatch("[0-9a-f]{64}", workload) or workload != candidate.get("workload_sha256"):
        raise ValueError("baseline and candidate must provide the same frozen workload digest")
    performance = spec["performance"]
    if baseline["engine"] != performance["baseline"]:
        raise ValueError("baseline engine differs from spec")
    if performance.get("baseline_version") and baseline["engine_version"] != performance["baseline_version"]:
        raise ValueError("baseline version differs from spec")
    metrics = performance["required_metrics"]
    statistics = performance["latency_statistics"]
    if not {"ttft", "tpot"} <= set(metrics) or not statistics:
        raise ValueError("TTFT, TPOT and latency statistics are required")
    ratios = [(metric, statistic) for metric in metrics for statistic in statistics]
    slo = {key: value for key, value in spec["workload"].get("slo", {}).items() if value is not None}
    left = summarize(baseline, spec, ratios)
    right = summarize(candidate, spec, set(ratios) | {SLO_METRICS[key] for key in slo})
    bound = number(performance["max_slowdown"], "max_slowdown", positive=True)
    if max_slowdown is not None and number(max_slowdown, "max_slowdown", positive=True) != bound:
        raise ValueError("--max-slowdown differs from spec")
    cases = []
    for (case, concurrency), metrics_by_statistic in sorted(left.items()):
        observed = right[case, concurrency]
        checks = []
        for metric, statistic in ratios:
            before = metrics_by_statistic[metric, statistic]
            after = observed[metric, statistic]
            ratio = number(after / before, f"{case} {metric} ratio", positive=True)
            checks.append({
                "metric": metric, "statistic": statistic, "baseline": before, "candidate": after,
                "ratio": ratio, "passed": ratio <= bound,
            })
        for key, threshold in slo.items():
            metric, statistic = SLO_METRICS[key]
            value = observed[metric, statistic]
            passed = value >= threshold if statistic is None else value <= threshold
            checks.append({"slo": key, "value": value, "threshold": threshold, "passed": passed})
        cases.append({"id": case, "concurrency": concurrency, "checks": checks})
    return {
        "identity": identity, "max_slowdown": bound, "cases": cases,
        "passed": bool(cases) and all(check["passed"] for case in cases for check in case["checks"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    args = parser.parse_args()
    try:
        baseline = read_json(args.baseline)
        candidate = read_json(args.candidate)
        report = compare(baseline, candidate, load_spec(args.spec), sha256(args.spec))
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps({**report, "baseline": baseline, "candidate": candidate}, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
