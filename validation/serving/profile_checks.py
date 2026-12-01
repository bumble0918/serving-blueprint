"""Checks that a serving profile contains evidence for required behavior."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .common import result, trace_events


EVENT_ALIASES = {
    "batch": (("batch",),),
    "mixed": (("mixed",),),
    "prefill_chunk": (("prefill", "chunk"), ("chunk", "prefill")),
    "async_step": (("async", "step"), ("submit", "step"), ("dispatch", "step")),
    "prefix_hit": (("prefix", "hit"), ("prefix", "reuse"), ("cache", "hit")),
    "state_allocate": (("state", "alloc"), ("kv", "alloc"), ("cache", "alloc")),
    "state_reclaim": (("state", "reclaim"), ("state", "free"), ("cache", "reclaim")),
    "draft": (("draft",),),
    "verify": (("verify",), ("verification",)),
    "accepted": (("accepted",), ("accept",)),
}


def _event_text(event: dict[str, Any]) -> str:
    args = event.get("args")
    return " ".join(
        str(value)
        for value in (event.get("name", ""), event.get("cat", ""), args or {})
    ).lower()


def _matches(text: str, event_name: str) -> bool:
    aliases = EVENT_ALIASES.get(event_name, ((event_name,),))
    return any(all(term in text for term in terms) for terms in aliases)


def check_features(
    trace_path: Path | None,
    required_features: set[str],
    contract: dict[str, Any],
) -> list[dict[str, Any]]:
    profile_contract = contract.get("features") or {}
    profile_features = {
        feature: details
        for feature, details in profile_contract.items()
        if isinstance(details, dict) and details.get("profile_events")
    }
    relevant = sorted(required_features & set(profile_features))
    if not relevant:
        return []
    if trace_path is None:
        return [
            result(
                f"profile.{feature}",
                feature,
                "failed",
                expected={"profile_evidence": True},
                error="required behavior feature has no profile trace",
            )
            for feature in relevant
        ]
    try:
        events = trace_events(trace_path)
    except (OSError, ValueError) as exc:
        return [
            result(
                f"profile.{feature}",
                feature,
                "failed",
                expected={"profile_evidence": True},
                evidence=[trace_path],
                error=exc,
            )
            for feature in relevant
        ]
    texts = [_event_text(event) for event in events]
    checks = []
    for feature in relevant:
        required_events = profile_features[feature]["profile_events"]
        missing = [
            event_name
            for event_name in required_events
            if not any(_matches(text, event_name) for text in texts)
        ]
        checks.append(result(
            f"profile.{feature}",
            feature,
            "observed",
            expected={"profile_events": list(required_events)},
            observed={"event_count": len(events), "missing": missing},
            evidence=[trace_path],
            error=f"missing profile event evidence: {missing}" if missing else None,
        ))
    return checks
