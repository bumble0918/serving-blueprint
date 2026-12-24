"""Run static and runtime validation for a generated serving package."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from scripts.evidence import HEX40_RE, load_spec, package_digest, sha256
from validation.targets import build_serving_identity, resolve_target_config, verify_serving_unchanged

from .behavior_evidence import check_behavior
from .cli_checks import (
    add_deployment_flags,
    add_parallel_flags,
    check_feature_declarations,
    check_help,
    check_manifest,
)
from .common import feature_set, load_yaml, required_serving_probes, result
from .http_checks import (
    check_basic_endpoints,
    check_chat,
    check_repeated_prefix,
    request,
)
from .metrics_checks import (
    check_json_metric_deltas,
    check_json_metric_paths,
    check_metric_deltas,
    check_metric_families,
)
from .profile_checks import check_features
from .service_process import ServiceProcess


def _resolve_path(value: Any, base: Path) -> Path | None:
    if not value:
        return None
    path = Path(str(value))
    return path if path.is_absolute() else (base / path).resolve()


def _resolve_command(command: list[str], service_root: Path) -> list[str]:
    placeholder = "$" + "{SERVICE_ROOT}"
    resolved = []
    for item in command:
        value = item.replace(placeholder, str(service_root))
        if value.startswith("./"):
            value = str(service_root / value[2:])
        resolved.append(value)
    return resolved


def _write_report(path: Path, checks: list[dict[str, Any]], metadata: dict[str, Any]) -> int:
    status_values = {check["status"] for check in checks}
    if "failed" in status_values:
        status = "failed"
        exit_code = 1
    elif "inconclusive" in status_values or "skipped" in status_values:
        status = "partial"
        exit_code = 2
    else:
        status = "passed"
        exit_code = 0
    report = {
        "schema": 1,
        "status": status,
        "checks": checks,
        "metadata": metadata,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return exit_code


def _load_contract() -> dict[str, Any]:
    contract_path = Path(__file__).resolve().parents[2] / "contracts" / "serving_contract.yaml"
    return load_yaml(contract_path)


def _required_cli_flags(
    contract: dict[str, Any],
    required_features: set[str],
    parallel_sizes: dict[str, int],
) -> tuple[str, ...]:
    flags: list[str] = list(contract.get("required_cli_flags") or [])
    feature_flags = contract.get("feature_cli_flags") or {}
    for feature in sorted(required_features):
        for flag in feature_flags.get(feature, ()):
            if flag not in flags:
                flags.append(flag)
    for flag in parallel_sizes:
        if flag not in flags:
            flags.append(flag)
    return tuple(flags)


def _run(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).resolve()
    service_root = Path(args.service_root).resolve()
    manifest_path = Path(args.manifest).resolve()
    output_path = Path(args.output).resolve()
    checks: list[dict[str, Any]] = []
    metadata = {
        "spec": str(spec_path),
        "service_root": str(service_root),
        "manifest": str(manifest_path),
    }

    try:
        spec = load_spec(spec_path)
        manifest = load_yaml(manifest_path)
        contract = _load_contract()
    except (OSError, ValueError, RuntimeError) as exc:
        return _write_report(
            output_path,
            [result("validator.input", "validator", "failed", error=exc)],
            metadata,
        )

    spec_hash = sha256(spec_path)
    target_cfg = None
    try:
        if spec.get("schema") == 2:
            target_cfg = resolve_target_config(spec)
            target_desc = Path(args.target_descriptor).resolve() if args.target_descriptor else None
            baseline_pkg = Path(args.baseline_package).resolve() if args.baseline_package else None
            identity = build_serving_identity(
                service_root,
                spec,
                spec_hash,
                target_cfg,
                pypto_revision=args.pypto_revision,
                target_descriptor_path=target_desc,
                baseline_package_path=baseline_pkg,
            )
            metadata["target_type"] = target_cfg["type"]
        else:
            identity = {"spec_sha256": spec_hash}
            if not args.static_only:
                try:
                    identity["package_sha256"] = package_digest(service_root)
                except (OSError, ValueError):
                    pass
            if args.pypto_revision:
                if not HEX40_RE.fullmatch(args.pypto_revision):
                    raise ValueError("pypto_revision must be a 40-char lowercase hex commit")
                identity["pypto_revision"] = args.pypto_revision
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _write_report(
            output_path,
            [result("validator.identity", "validator", "failed", error=exc)],
            metadata,
        )
    metadata["identity"] = identity
    metadata["scope"] = "static" if args.static_only else "runtime"

    required, optional, disabled = feature_set(spec)
    metadata["required_features"] = sorted(required)
    metadata["optional_features"] = sorted(optional)
    metadata["disabled_features"] = sorted(disabled)

    checks.extend(check_manifest(manifest, service_root))
    checks.extend(check_feature_declarations(manifest, required, disabled))
    if any(check["status"] == "failed" for check in checks):
        return _write_report(output_path, checks, metadata)

    service = manifest["service"]
    metadata["metrics_format"] = service.get("metrics_format", "prometheus")
    deployment = spec.get("deployment") or {}
    command = _resolve_command(service["command"], service_root)
    env_script = _resolve_path(
        deployment.get("pypto_env_script"),
        spec_path.parent,
    )
    check_cli = True if target_cfg is None else target_cfg["check_cli_flags"]
    metadata["cli_flags_checked"] = check_cli
    if check_cli:
        try:
            command, parallel_sizes = add_parallel_flags(
                command, deployment, contract["parallel_cli_flags"],
            )
            command = add_deployment_flags(command, deployment)
        except ValueError as exc:
            checks.append(result("cli.parallel_sizes", "cli-contract", "failed", error=exc))
            return _write_report(output_path, checks, metadata)
        if parallel_sizes:
            metadata["parallel_sizes"] = parallel_sizes
        required_flags = _required_cli_flags(contract, required, parallel_sizes)
        checks.extend(check_help(
            command,
            service_root,
            flags=required_flags,
            env_script=env_script,
        ))

    if args.static_only or any(check["status"] == "failed" for check in checks):
        return _write_report(output_path, checks, metadata)

    host = service.get("host") or (spec.get("deployment") or {}).get("host") or "127.0.0.1"
    port = service.get("port") or (spec.get("deployment") or {}).get("port") or 8000
    endpoints = service.get("endpoints") or {}
    metrics_format = service.get("metrics_format", "prometheus")
    metrics_paths = service.get("metrics_paths") or {}
    metrics_types = service.get("metrics_types") or {}
    model_name = (
        service.get("model_name")
        or (spec.get("deployment") or {}).get("served_model_name")
        or "validation"
    )
    log_path = output_path.with_name("serving-validation.log")
    process = ServiceProcess(
        command,
        cwd=service_root,
        log_path=log_path,
        host=host,
        port=port,
        env_script=env_script,
    )
    base_url = process.base_url
    health_path = endpoints.get("health", "/health")
    startup_timeout = float(service.get("startup_timeout_seconds", 120))
    shutdown_timeout = float(service.get("shutdown_timeout_seconds", 30))
    metrics_before = ""
    ready = False

    try:
        process.start()
        ready = process.wait_ready(health_path, startup_timeout)
        checks.append(result(
            "runtime.start",
            "service-lifecycle",
            "passed" if ready else "failed",
            expected={"health_status": 200},
            observed={"base_url": base_url, "ready": ready},
            evidence=[log_path],
            error="service did not become ready" if not ready else None,
        ))
        if ready and "ttft-tpot-observability" in required:
            metrics_path = endpoints.get("metrics", "/metrics")
            before_response = request(base_url, metrics_path)
            metrics_before = before_response.body.decode("utf-8", errors="replace")
            checks.append(result(
                "metrics.endpoint",
                "ttft-tpot-observability",
                "passed" if before_response.status == 200 else "failed",
                expected={"status": 200},
                observed={"status": before_response.status},
                error=before_response.error,
            ))

        if ready and "http" in required:
            checks.extend(check_basic_endpoints(base_url, endpoints, model_name))
            checks.append(check_chat(base_url, endpoints, stream=False, model_name=model_name))

        if ready and "sse" in required:
            checks.append(check_chat(base_url, endpoints, stream=True, model_name=model_name))

        if ready and "prefix-caching" in required:
            checks.append(check_repeated_prefix(base_url, endpoints, model_name=model_name))

        if ready and "ttft-tpot-observability" in required:
            if "http" not in required:
                checks.append(check_chat(base_url, endpoints, stream=False, model_name=model_name))
            after_response = request(base_url, metrics_path)
            metrics_after = after_response.body.decode("utf-8", errors="replace")
            if after_response.status == 200:
                if metrics_format == "json":
                    checks.append(check_json_metric_paths(metrics_after, metrics_paths))
                    checks.append(check_json_metric_deltas(
                        metrics_before, metrics_after, metrics_paths, metrics_types,
                    ))
                else:
                    checks.append(check_metric_families(metrics_after, contract))
                    checks.append(check_metric_deltas(metrics_before, metrics_after, contract))
            else:
                checks.append(result(
                    "metrics.after",
                    "ttft-tpot-observability",
                    "failed",
                    expected={"status": 200},
                    observed={"status": after_response.status},
                    error=after_response.error,
                ))
    except (OSError, ValueError, RuntimeError) as exc:
        checks.append(result("runtime.process", "service-lifecycle", "failed", error=exc))
    finally:
        return_code = process.stop(shutdown_timeout)
        clean = return_code in (0, -15, -2) and not process.forced_stop and not process.port_open()
        checks.append(result(
            "runtime.shutdown",
            "service-lifecycle",
            "passed" if clean else "failed",
            expected={"clean_shutdown": True},
            observed={"returncode": return_code, "forced_stop": process.forced_stop},
            evidence=[log_path],
            error="service did not exit cleanly or its port remains reachable" if not clean else None,
        ))

    if ready:
        expected_probes = required_serving_probes(required, metrics_format, require_cli_flags=check_cli)
        observed_probes = {check["id"] for check in checks}
        missing_probes = sorted(expected_probes - observed_probes)
        if missing_probes:
            checks.append(result(
                "validation.probes",
                "service-manifest",
                "failed",
                expected={"probes": sorted(expected_probes)},
                observed={"missing": missing_probes},
                error=f"runtime validation did not produce required probes: {missing_probes}",
            ))

    profile_value = args.profile_trace
    if not profile_value:
        evidence = manifest.get("evidence") or {}
        if isinstance(evidence, dict):
            profile_value = evidence.get("profile_trace")
    profile_path = _resolve_path(profile_value, service_root)
    checks.extend(check_features(profile_path, required, contract) if profile_path else [])
    try:
        behavior_path = Path(args.behavior_evidence).resolve() if args.behavior_evidence else None
        checks.extend(check_behavior(required, behavior_path, identity, service_root, contract))
        if behavior_path is not None:
            metadata["behavior_evidence"] = {
                "path": os.path.relpath(behavior_path, output_path.parent),
                "sha256": sha256(behavior_path),
            }
        if sha256(spec_path) != identity["spec_sha256"]:
            raise ValueError("task input changed during serving validation")
        if target_cfg is not None:
            verify_serving_unchanged(service_root, identity, target_cfg)
        elif "package_sha256" in identity and package_digest(service_root) != identity["package_sha256"]:
            raise ValueError("production files changed during serving validation")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        checks.append(result("behavior.evidence", "validator", "failed", error=exc))
    return _write_report(output_path, checks, metadata)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, help="input scenario input_spec.yaml")
    parser.add_argument("--service-root", required=True, help="generated service directory")
    parser.add_argument("--manifest", required=True, help="generated serving_manifest.yaml")
    parser.add_argument("--output", required=True, help="JSON evidence output")
    parser.add_argument("--profile-trace", help="Chrome trace used for behavior checks")
    parser.add_argument("--behavior-evidence", help="Reviewed target-device behavior report")
    parser.add_argument("--pypto-revision", help="Full PyPTO commit observed in the target runtime")
    parser.add_argument("--target-descriptor", help="Integrated target descriptor JSON (schema: 2)")
    parser.add_argument("--baseline-package", help="Standalone baseline package dir (graduation_compare)")
    parser.add_argument("--static-only", action="store_true")
    args = parser.parse_args()
    try:
        return _run(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return _write_report(Path(args.output), [result("validator.input", "validator", "failed", error=exc)], {})


if __name__ == "__main__":
    sys.exit(main())
