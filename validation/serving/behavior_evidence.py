"""Check references to task-specific serving tests executed on the target device."""

from scripts.evidence import check_identity, nonempty, read_json, verified_artifacts

from .common import result

BUILT_IN_PROBES = {"http", "sse", "ttft-tpot-observability"}


def check_behavior(required, path, identity, service_root, contract=None, *, outside=None):
    features = required - BUILT_IN_PROBES
    contract_features = (contract or {}).get("features") or {}
    if not features:
        return []
    outside_roots = tuple(
        root for root in ((service_root,) if outside is None else outside)
        if root is not None
    )
    records = {}
    if path is not None:
        if any(path.is_relative_to(root) for root in outside_roots):
            raise ValueError("behavior evidence must be outside the service package")
        report = read_json(path)
        seen = check_identity(report["identity"], identity["spec_sha256"])
        if seen != identity:
            raise ValueError("behavior evidence identity differs from the current run")
        records = report["features"]
        if not isinstance(records, dict):
            raise ValueError("behavior evidence features must be a mapping")
    checks = []
    for feature in sorted(features):
        entry = records.get(feature)
        if entry is None:
            checks.append(result(f"behavior.{feature}", feature, "inconclusive",
                                 error="missing target-device behavior evidence"))
            continue
        status = entry["status"]
        if status not in ("passed", "failed", "inconclusive"):
            raise ValueError(f"{feature}: invalid behavior evidence status")
        case_id = nonempty(entry["case_id"], f"{feature}.case_id")
        artifacts = verified_artifacts(entry["artifacts"], path, outside=outside_roots)
        expected_cases = (contract_features.get(feature) or {}).get("behavior_cases", ())
        cases = entry.get("cases", {})
        if not isinstance(cases, dict):
            raise ValueError(f"{feature}: cases must be a mapping")
        missing_cases = [case for case in expected_cases if case not in cases]
        unexpected_cases = [case for case in cases if case not in expected_cases] if expected_cases else []
        if unexpected_cases:
            raise ValueError(f"{feature}: unexpected behavior cases {unexpected_cases}")
        failed_cases = [case for case, case_status in cases.items()
                        if case_status == "failed"]
        inconclusive_cases = [case for case, case_status in cases.items()
                              if case_status == "inconclusive"]
        invalid_cases = [case for case, case_status in cases.items()
                         if case_status not in ("passed", "failed", "inconclusive")]
        if invalid_cases:
            status = "failed"
        if failed_cases:
            status = "failed"
        if (missing_cases or inconclusive_cases) and status == "passed":
            status = "inconclusive"
        checks.append(result(f"behavior.{feature}", feature, status,
                             observed={"case_id": case_id, "source": "target-device report",
                                       "missing_cases": missing_cases,
                                       "failed_cases": failed_cases,
                                       "inconclusive_cases": inconclusive_cases,
                                       "invalid_cases": invalid_cases},
                             evidence=artifacts))
    return checks
