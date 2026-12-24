"""Stateless target inspection, identity builders, and graduation comparison."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from scripts.evidence import (
    HEX40_RE,
    PRODUCTION_FILES,
    VALID_TARGET_TYPES,
    directory_digest,
    nonempty,
    number,
    package_digest,
    read_json,
    strict_bool,
)
from validation.performance.compare_performance import summarize

FORBIDDEN_REFERENCE_ENGINES = {"vllm", "vllm-ascend"}
FORBIDDEN_STRICT_DEPS = FORBIDDEN_REFERENCE_ENGINES | {
    "pypto",
    "simpler",
    "ptoas",
    "pto-isa",
    "pypto-lib",
    "pypto-serving",
}
VALID_PACKAGING_PROFILES = {"flexible", "strict_12_file"}


def check_outside_dirs(paths: list[Path], forbidden_dir: Path, label: str) -> None:
    resolved_dir = Path(forbidden_dir).resolve()
    for path in paths:
        if path.is_relative_to(resolved_dir):
            raise ValueError(f"Evidence must be outside the {label}: {path}")


def resolve_target_config(spec: dict[str, Any]) -> dict[str, Any]:
    """Resolve target type and options with schema-1 backward compatibility."""
    schema_version = spec.get("schema")
    raw_target = spec.get("target")
    if raw_target is None:
        if schema_version == 1:
            return {
                "type": "standalone_artifact",
                "packaging_profile": "strict_12_file",
                "require_pin": True,
                "check_cli_flags": True,
                "model_family": None,
                "graduation_thresholds": {
                    "max_accuracy_drop_percent": 0.5,
                    "max_slowdown": 1.05,
                },
            }
        raise ValueError("schema-2 spec requires a target mapping")
    if not isinstance(raw_target, dict):
        raise ValueError("spec.target must be a mapping")

    target_type = raw_target.get("type", "standalone_artifact")
    if target_type not in VALID_TARGET_TYPES:
        raise ValueError(f"Unsupported target.type: {target_type!r}")

    default_profile = "strict_12_file" if schema_version == 1 else "flexible"
    packaging_profile = raw_target.get("packaging_profile", default_profile)
    if packaging_profile not in VALID_PACKAGING_PROFILES:
        raise ValueError(f"Unsupported target.packaging_profile: {packaging_profile!r}")

    require_pin = (
        strict_bool(raw_target["require_pin"], "target.require_pin")
        if "require_pin" in raw_target
        else packaging_profile == "strict_12_file"
    )
    check_cli_flags = (
        strict_bool(raw_target["check_cli_flags"], "target.check_cli_flags")
        if "check_cli_flags" in raw_target
        else schema_version == 1
    )

    thresholds_raw = raw_target.get("graduation_thresholds")
    if thresholds_raw is None:
        thresholds_raw = {}
    elif not isinstance(thresholds_raw, dict):
        raise ValueError("target.graduation_thresholds must be a mapping")
    thresholds = {
        "max_accuracy_drop_percent": number(
            thresholds_raw.get("max_accuracy_drop_percent", 0.5),
            "graduation_thresholds.max_accuracy_drop_percent",
            minimum=0,
            maximum=100,
        ),
        "max_slowdown": number(
            thresholds_raw.get("max_slowdown", 1.05),
            "graduation_thresholds.max_slowdown",
            positive=True,
        ),
    }

    model_family = raw_target.get("model_family")
    if target_type in {"pypto_serving_integrated", "graduation_compare"} or model_family is not None:
        model_family = nonempty(model_family, "target.model_family")

    return {
        "type": target_type,
        "packaging_profile": packaging_profile,
        "require_pin": require_pin,
        "check_cli_flags": check_cli_flags,
        "model_family": model_family,
        "graduation_thresholds": thresholds,
    }


def _check_requirements_txt(req_path: Path, *, forbidden_deps: set[str]) -> None:
    for line in req_path.read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        if entry.startswith("-"):
            raise ValueError(f"Requirement options or includes are not allowed in requirements.txt: {entry!r}")
        match = re.match(r"[A-Za-z0-9_.-]+", entry)
        if not match or entry[match.end():].lstrip().startswith(("/", "@")):
            raise ValueError("Use named package requirements")
        normalized = re.sub(r"[-_.]+", "-", match[0]).lower()
        if normalized in forbidden_deps:
            raise ValueError(f"Runtime or reference package listed in requirements.txt: {normalized}")


def _check_pin(root: Path, *, required: bool) -> str | None:
    pin_path = root / "pypto.pin"
    if not pin_path.exists():
        if required:
            raise ValueError("Missing required pypto.pin")
        return None
    if not pin_path.is_file() or pin_path.is_symlink():
        raise ValueError("pypto.pin must be a regular file")
    pin = pin_path.read_text(encoding="utf-8").strip()
    if not HEX40_RE.fullmatch(pin):
        raise ValueError("pypto.pin must contain one full PyPTO git commit")
    return pin


def inspect_standalone_package(
    root: Path,
    served_model_name: str,
    *,
    packaging_profile: str = "flexible",
    require_pin: bool | None = None,
) -> tuple[str, str | None]:
    """Inspect a standalone serving artifact under flexible or strict_12_file profile."""
    if packaging_profile not in VALID_PACKAGING_PROFILES:
        raise ValueError(f"Unsupported packaging_profile: {packaging_profile!r}")
    root = Path(root)
    if root.is_symlink():
        raise ValueError(f"Package root must not be a symbolic link: {root}")
    if not root.is_dir():
        raise ValueError(f"Package directory does not exist: {root}")
    if require_pin is None:
        require_pin = packaging_profile == "strict_12_file"

    if packaging_profile == "strict_12_file":
        if root.name != f"pypto-serving-{served_model_name}":
            raise ValueError("package directory name differs from deployment.served_model_name")
        for path in root.rglob("*"):
            relative = path.relative_to(root).as_posix()
            if not path.is_symlink():
                if relative == "serving" and path.is_dir():
                    continue
                if relative in PRODUCTION_FILES and path.is_file():
                    continue
            raise ValueError(f"Unexpected package entry: {relative}")
        digest = package_digest(root)
        if not (root / "run.sh").stat().st_mode & 0o111:
            raise ValueError("package run.sh must be executable")
        pin = _check_pin(root, required=True)
        _check_requirements_txt(root / "requirements.txt", forbidden_deps=FORBIDDEN_STRICT_DEPS)
        return digest, pin

    digest = directory_digest(root)
    run_sh = root / "run.sh"
    if run_sh.exists() and (not run_sh.is_file() or not (run_sh.stat().st_mode & 0o111)):
        raise ValueError("package run.sh must be an executable regular file")
    pin = _check_pin(root, required=require_pin)
    req_path = root / "requirements.txt"
    if req_path.is_file() and not req_path.is_symlink():
        _check_requirements_txt(req_path, forbidden_deps=FORBIDDEN_REFERENCE_ENGINES)
    return digest, pin


def inspect_integrated_target(
    descriptor: dict[str, Any],
    *,
    expected_model_family: str | None = None,
) -> dict[str, Any]:
    """Validate an integrated target descriptor (source revisions and model family)."""
    if not isinstance(descriptor, dict):
        raise ValueError("Integrated target descriptor must be a JSON object")
    revs = descriptor.get("source_revisions")
    if not isinstance(revs, dict) or not revs:
        raise ValueError("Integrated target descriptor requires a nonempty source_revisions mapping")
    normalized_revs: dict[str, str] = {}
    for name, commit in revs.items():
        key = nonempty(name, "source_revisions key")
        val = str(commit)
        if not HEX40_RE.fullmatch(val):
            raise ValueError(f"Integrated target descriptor has invalid source_revisions[{key!r}]")
        normalized_revs[key] = val
    model_family = nonempty(descriptor.get("model_family"), "model_family")
    if expected_model_family is not None and model_family != expected_model_family:
        raise ValueError(
            f"Integrated target model_family {model_family!r} differs from spec {expected_model_family!r}"
        )
    return {"source_revisions": normalized_revs, "model_family": model_family}


def _standalone_identity(
    package_path: Path,
    spec: dict[str, Any],
    spec_hash: str,
    target_cfg: dict[str, Any],
    *,
    pypto_revision: str | None = None,
    include_target_type: bool = True,
) -> tuple[dict[str, Any], Path, tuple[str, str | None]]:
    pkg_root = Path(package_path).resolve()
    digest, pin = inspect_standalone_package(
        pkg_root,
        spec["deployment"]["served_model_name"],
        packaging_profile=target_cfg["packaging_profile"],
        require_pin=target_cfg["require_pin"],
    )
    if pypto_revision is not None and pin is not None and pypto_revision != pin:
        raise ValueError(f"pypto_revision {pypto_revision} conflicts with pypto.pin {pin}")
    revision = pypto_revision or pin
    if revision is not None and not HEX40_RE.fullmatch(revision):
        raise ValueError("pypto_revision must be a 40-char lowercase hex commit")
    identity: dict[str, Any] = {"spec_sha256": spec_hash, "package_sha256": digest}
    if include_target_type:
        identity["target_type"] = "standalone_artifact"
    if revision is not None:
        identity["pypto_revision"] = revision
    return identity, pkg_root, (digest, pin)


def _integrated_identity(
    descriptor_path: Path,
    spec_hash: str,
    target_cfg: dict[str, Any],
    *,
    include_target_type: bool = True,
) -> dict[str, Any]:
    desc = inspect_integrated_target(
        read_json(descriptor_path),
        expected_model_family=target_cfg["model_family"],
    )
    identity: dict[str, Any] = {
        "spec_sha256": spec_hash,
        "source_revisions": desc["source_revisions"],
        "model_family": desc["model_family"],
    }
    if include_target_type:
        identity["target_type"] = "pypto_serving_integrated"
    return identity


def resolve_release_identity(
    spec: dict[str, Any],
    spec_hash: str,
    target_cfg: dict[str, Any],
    *,
    package_path: Path | None,
    target_descriptor_path: Path | None,
    evidence_paths: list[Path],
) -> tuple[dict[str, Any], Path | None, tuple[str, str | None] | None]:
    """Build expected release identity and optional baseline/production package root."""
    target_type = target_cfg["type"]
    if target_type == "standalone_artifact":
        if package_path is None:
            raise ValueError("standalone_artifact release requires --package")
        check_outside_dirs(evidence_paths, package_path, "production package")
        identity, pkg_root, pair = _standalone_identity(
            package_path,
            spec,
            spec_hash,
            target_cfg,
            include_target_type=(spec.get("schema") != 1),
        )
        return identity, pkg_root, pair
    if target_type == "pypto_serving_integrated":
        if target_descriptor_path is None:
            raise ValueError("pypto_serving_integrated release requires --target-descriptor")
        return _integrated_identity(target_descriptor_path, spec_hash, target_cfg), None, None
    if package_path is None or target_descriptor_path is None:
        raise ValueError("graduation_compare release requires --package and --target-descriptor")
    check_outside_dirs(evidence_paths, package_path, "baseline package")
    baseline_id, pkg_root, pair = _standalone_identity(
        package_path, spec, spec_hash, target_cfg, include_target_type=False,
    )
    candidate_id = _integrated_identity(
        target_descriptor_path, spec_hash, target_cfg, include_target_type=False,
    )
    return {
        "target_type": "graduation_compare",
        "spec_sha256": spec_hash,
        "baseline": baseline_id,
        "candidate": candidate_id,
    }, pkg_root, pair


def build_serving_identity(
    service_root: Path,
    spec: dict[str, Any],
    spec_hash: str,
    target_cfg: dict[str, Any],
    *,
    pypto_revision: str | None = None,
    target_descriptor_path: Path | None = None,
    baseline_package_path: Path | None = None,
) -> dict[str, Any]:
    """Build identity emitted by validation.serving.run_serving_validation."""
    target_type = target_cfg["type"]
    if target_type == "standalone_artifact":
        identity, _, _ = _standalone_identity(
            service_root, spec, spec_hash, target_cfg, pypto_revision=pypto_revision,
        )
        return identity
    if target_type == "pypto_serving_integrated":
        if target_descriptor_path is None:
            raise ValueError("pypto_serving_integrated serving validation requires --target-descriptor")
        return _integrated_identity(target_descriptor_path, spec_hash, target_cfg)
    if baseline_package_path is None or target_descriptor_path is None:
        raise ValueError(
            "graduation_compare serving validation requires --baseline-package and --target-descriptor"
        )
    baseline_id, _, _ = _standalone_identity(
        baseline_package_path, spec, spec_hash, target_cfg, include_target_type=False,
    )
    candidate_id = _integrated_identity(
        target_descriptor_path, spec_hash, target_cfg, include_target_type=False,
    )
    return {
        "target_type": "graduation_compare",
        "spec_sha256": spec_hash,
        "baseline": baseline_id,
        "candidate": candidate_id,
    }


def verify_serving_unchanged(service_root: Path, identity: dict[str, Any], target_cfg: dict[str, Any]) -> None:
    """Verify standalone package digest did not drift during serving validation."""
    if target_cfg["type"] != "standalone_artifact" or "package_sha256" not in identity:
        return
    current = (
        package_digest(service_root)
        if target_cfg["packaging_profile"] == "strict_12_file"
        else directory_digest(service_root)
    )
    if current != identity["package_sha256"]:
        raise ValueError("production files changed during serving validation")


def compare_graduation_performance(
    baseline_perf: dict[str, Any],
    candidate_perf: dict[str, Any],
    spec: dict[str, Any],
    *,
    max_slowdown: float,
) -> dict[str, Any]:
    """Compare all spec performance matrix medians directly via compare_performance.summarize."""
    bound = number(max_slowdown, "max_slowdown", positive=True)
    perf_spec = spec["performance"]
    required_values = [
        (metric, stat)
        for metric in perf_spec["required_metrics"]
        for stat in perf_spec["latency_statistics"]
    ]
    slo = (spec.get("workload") or {}).get("slo") or {}
    if slo.get("min_output_tokens_per_s") is not None:
        required_values.append(("output_tokens_per_s", None))

    base_medians = summarize(baseline_perf, spec, required_values)
    cand_medians = summarize(candidate_perf, spec, required_values)
    if set(base_medians) != set(cand_medians):
        raise ValueError("graduation baseline and candidate performance points differ")

    checks: list[dict[str, Any]] = []
    for (case_id, conc) in sorted(base_medians):
        point = f"{case_id}@c{conc}"
        for metric, stat in required_values:
            base_val = base_medians[(case_id, conc)][(metric, stat)]
            cand_val = cand_medians[(case_id, conc)][(metric, stat)]
            ratio = cand_val / base_val
            if stat is None:
                ok = ratio >= 1.0 / bound
                checks.append({
                    "point": point,
                    "metric": metric,
                    "baseline": base_val,
                    "candidate": cand_val,
                    "ratio": round(ratio, 6),
                    "min_ratio": round(1.0 / bound, 6),
                    "passed": ok,
                })
            else:
                ok = ratio <= bound
                checks.append({
                    "point": point,
                    "metric": f"{metric}.{stat}",
                    "baseline": base_val,
                    "candidate": cand_val,
                    "ratio": round(ratio, 6),
                    "max_slowdown": bound,
                    "passed": ok,
                })
    return {"passed": bool(checks) and all(c["passed"] for c in checks), "checks": checks}
