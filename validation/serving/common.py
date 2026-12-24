"""Shared helpers for generated-serving validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML is required for serving validation") from exc
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected mapping in {path}")
    return value


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected object in {path}")
    return value


def result(check_id: str, feature: str, status: str, *, expected=None, observed=None,
           evidence=None, error=None) -> dict[str, Any]:
    item = {
        "id": check_id,
        "feature": feature,
        "status": status,
        "expected": {} if expected is None else expected,
        "observed": {} if observed is None else observed,
        "evidence": [str(path) for path in (evidence or [])],
    }
    if error:
        item["error"] = str(error)
    return item


def feature_set(spec: dict[str, Any]) -> tuple[set[str], set[str], set[str]]:
    features = spec.get("features") or {}
    if not isinstance(features, dict):
        raise ValueError("features must be a mapping")
    groups = []
    for key in ("required", "optional", "disabled"):
        names = features.get(key, [])
        if not isinstance(names, list) or any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError(f"features.{key} must be a list of feature names")
        names_set = set(names)
        if len(names_set) != len(names) or any(names_set & group for group in groups):
            raise ValueError(f"Duplicate or conflicting entries in features.{key}")
        groups.append(names_set)
    return groups[0], groups[1], groups[2]


def trace_events(path: Path) -> list[dict[str, Any]]:
    trace = load_json(path)
    events = trace.get("traceEvents")
    if not isinstance(events, list):
        raise ValueError("trace must contain traceEvents")
    return [event for event in events if isinstance(event, dict)]


def required_serving_probes(
    required: set[str],
    metrics_format: str = "prometheus",
    *,
    require_cli_flags: bool = True,
) -> set[str]:
    if metrics_format not in ("prometheus", "json"):
        raise ValueError(f"unsupported metrics format: {metrics_format}")
    probes = {"manifest.command", "manifest.features", "runtime.start", "runtime.shutdown"}
    if require_cli_flags:
        probes.add("cli.required_flags")
    for feature, feature_probes in (
        ("http", {"http.health", "http.models", "http.chat_completion"}),
        ("sse", {"http.sse"}),
    ):
        if feature in required:
            probes.update(feature_probes)
    if "ttft-tpot-observability" in required:
        probes.update(
            {"metrics.endpoint", "metrics.json.fields", "metrics.json.deltas"}
            if metrics_format == "json"
            else {"metrics.endpoint", "metrics.families", "metrics.deltas"}
        )
    return probes
