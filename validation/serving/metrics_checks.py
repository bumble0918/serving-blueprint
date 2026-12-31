"""Prometheus and JSON metrics checks for generated serving systems."""

from __future__ import annotations

import json
import math
import re
from typing import Any

from .common import result


JSON_METRIC_TYPES = frozenset(("counter", "gauge"))
REQUIRED_JSON_METRIC_TYPES = {
    "prompt_tokens": "counter",
    "generation_tokens": "counter",
    "ttft": "gauge",
    "tpot": "gauge",
}


_SAMPLE_RE = re.compile(
    r"^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{[^}]*\})?\s+"
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?=\s|$)"
)


def _family_base(name: str) -> str:
    name = name.rsplit(":", 1)[-1]
    for suffix in ("_bucket", "_count", "_sum", "_total"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def _matching_family(names: set[str], aliases: list[str]) -> str | None:
    for name in sorted(names):
        if _family_base(name) in aliases:
            return name
    return None


def metric_samples(text: str) -> dict[str, float]:
    samples: dict[str, float] = {}
    for line in text.splitlines():
        match = _SAMPLE_RE.match(line.strip())
        if not match:
            continue
        name, value = match.groups()
        value = float(value)
        if math.isfinite(value) and value >= 0:
            samples[name] = samples.get(name, 0.0) + value
    return samples


def check_metric_families(
    text: str,
    contract: dict[str, Any],
    *,
    feature: str = "ttft-tpot-observability",
) -> dict[str, Any]:
    names = set(metric_samples(text))
    families = contract.get("metrics") or {}
    missing: dict[str, list[str]] = {}
    matched: dict[str, str] = {}
    for semantic, aliases in families.items():
        candidate = _matching_family(names, aliases)
        if candidate:
            matched[semantic] = candidate
        else:
            missing[semantic] = list(aliases)
    status = "passed" if not missing else "failed"
    return result(
        "metrics.families",
        feature,
        status,
        expected={"semantic_families": sorted(families)},
        observed={"matched": matched, "metric_count": len(names)},
        error=f"missing metric families: {sorted(missing)}" if missing else None,
    )


def check_metric_deltas(before: str, after: str, contract: dict[str, Any]) -> dict[str, Any]:
    before_samples = metric_samples(before)
    after_samples = metric_samples(after)
    increased = {
        name for name, value in after_samples.items()
        if value > before_samples.get(name, 0.0)
    }
    required = ("prompt_tokens", "generation_tokens", "ttft", "tpot")
    missing = [
        key for key in required if not _matching_family(increased, contract["metrics"][key])
    ]
    return result(
        "metrics.deltas",
        "ttft-tpot-observability",
        "failed" if missing else "passed",
        expected={"request_metrics_with_delta": list(required)},
        observed={"increased": sorted(increased), "missing": missing},
    )


def _json_metric_value(document: dict[str, Any], path: str) -> Any:
    value: Any = document
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _json_metric_has_path(document: dict[str, Any], path: str) -> bool:
    value: Any = document
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return False
        value = value[part]
    return True


def _json_metrics(body: str) -> dict[str, Any]:
    document = json.loads(body)
    if not isinstance(document, dict):
        raise ValueError("JSON metrics must be an object")
    return document


def check_json_metric_paths(
    body: str,
    paths: dict[str, str],
    *,
    feature: str = "ttft-tpot-observability",
) -> dict[str, Any]:
    try:
        document = _json_metrics(body)
    except (json.JSONDecodeError, ValueError) as exc:
        return result("metrics.json.fields", feature, "failed", error=exc)
    missing = [name for name, path in paths.items() if not _json_metric_has_path(document, path)]
    status = "passed" if not missing else "failed"
    return result(
        "metrics.json.fields",
        feature,
        status,
        expected={"paths": paths},
        observed={"missing": missing},
        error=f"missing JSON metric paths: {missing}" if missing else None,
    )


def check_json_metric_deltas(
    before: str,
    after: str,
    paths: dict[str, str],
    metric_types: dict[str, str] | None = None,
) -> dict[str, Any]:
    try:
        before_document = _json_metrics(before)
        after_document = _json_metrics(after)
    except (json.JSONDecodeError, ValueError) as exc:
        return result("metrics.json.deltas", "ttft-tpot-observability", "failed", error=exc)

    metric_types = metric_types or REQUIRED_JSON_METRIC_TYPES
    counters = {name for name, metric_type in metric_types.items()
                if metric_type == "counter"}
    gauges = {name for name, metric_type in metric_types.items()
              if metric_type == "gauge"}
    missing = []
    changed = {}
    after_values = {}
    required_counters = [name for name, metric_type in REQUIRED_JSON_METRIC_TYPES.items()
                         if metric_type == "counter"]
    missing.extend(name for name in required_counters if name not in paths)
    for name, path in paths.items():
        before_value = _json_metric_value(before_document, path)
        after_value = _json_metric_value(after_document, path)
        before_present = _json_metric_has_path(before_document, path)
        after_present = _json_metric_has_path(after_document, path)
        if not after_present or (name in counters and not before_present):
            missing.append(name)
            continue
        if name in counters:
            if (type(before_value) not in (int, float) or
                    type(after_value) not in (int, float) or
                    not math.isfinite(before_value) or not math.isfinite(after_value)):
                missing.append(name)
                continue
            changed[name] = after_value - before_value
            if changed[name] <= 0:
                missing.append(name)
        elif name in gauges:
            after_values[name] = after_value
            if (type(after_value) not in (int, float) or
                    not math.isfinite(after_value) or after_value < 0):
                if not (name == "tpot" and after_value is None):
                    missing.append(name)
            changed[name] = after_value
        else:
            missing.append(name)
    ttft = after_values.get("ttft")
    if type(ttft) not in (int, float) or not math.isfinite(ttft) or ttft <= 0:
        missing.append("ttft")
    generation_delta = changed.get("generation_tokens", 0)
    tpot = after_values.get("tpot")
    if tpot is not None and (
            type(tpot) not in (int, float) or not math.isfinite(tpot) or
            (generation_delta > 1 and tpot <= 0)):
        missing.append("tpot")
    elif generation_delta > 1 and tpot is None:
        missing.append("tpot")
    status = "passed" if not missing else "failed"
    return result(
        "metrics.json.deltas",
        "ttft-tpot-observability",
        status,
        expected={"counter_paths_increased": sorted(counters & paths.keys())},
        observed={"changed": changed, "missing": sorted(set(missing))},
        error=f"missing or unchanged JSON metric paths: {sorted(set(missing))}" if missing else None,
    )
