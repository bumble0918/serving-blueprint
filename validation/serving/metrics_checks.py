"""Prometheus metrics checks for generated serving systems."""

from __future__ import annotations

import math
import re
from typing import Any

from .common import result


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
