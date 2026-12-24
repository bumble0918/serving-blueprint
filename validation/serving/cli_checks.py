"""Static checks for the generated serving launcher."""

from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path
from typing import Any

from .common import load_yaml, result
from .metrics_checks import JSON_METRIC_TYPES, REQUIRED_JSON_METRIC_TYPES


DEPLOYMENT_FLAG_KEYS = (
    ("--long-prefill-token-threshold", "long_prefill_token_threshold"),
    ("--max-num-batched-tokens", "max_num_batched_tokens"),
    ("--max-num-seqs", "max_num_seqs"),
    ("--max-model-len", "max_model_len"),
)


def add_deployment_flags(command: list[str], deployment: dict[str, Any]) -> list[str]:
    launch_command = list(command)
    for flag, key in DEPLOYMENT_FLAG_KEYS:
        if key in deployment:
            minimum = 0 if key == "long_prefill_token_threshold" else 1
            _apply_int_flag(launch_command, [flag], deployment[key], key, minimum)
    return launch_command


def _apply_int_flag(command, flags, value, key, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"deployment.{key} must be an integer >= {minimum}")
    found = False
    for index, item in enumerate(command):
        option, separator, argument = item.partition("=")
        if option not in flags:
            continue
        found = True
        if not separator:
            argument = command[index + 1] if index + 1 < len(command) else ""
        try:
            supplied = int(argument)
        except ValueError:
            raise ValueError(f"{option} requires an integer, got {argument!r}") from None
        if supplied != value:
            raise ValueError(f"{option}={supplied} conflicts with deployment.{key}={value}")
    if not found:
        command.extend((flags[0], str(value)))


def add_parallel_flags(
    command: list[str],
    deployment: dict[str, Any],
    parallel_flags: dict[str, list[str]],
) -> tuple[list[str], dict[str, int]]:
    launch_command = list(command)
    requested_sizes = {}
    for key, flags in parallel_flags.items():
        if key not in deployment:
            continue
        size = deployment[key]
        _apply_int_flag(launch_command, flags, size, key, 1)
        requested_sizes[flags[0]] = size
    return launch_command, requested_sizes


def check_manifest(manifest: dict[str, Any], service_root: Path) -> list[dict[str, Any]]:
    if manifest.get("schema") != 1:
        return [result("manifest.schema", "service-manifest", "failed",
                        expected={"schema": 1}, observed={"schema": manifest.get("schema")},
                        error="manifest schema must be 1")]
    service = manifest.get("service")
    if not isinstance(service, dict) or not isinstance(service.get("command"), list):
        return [result("manifest.command", "service-manifest", "failed",
                        error="service.command must be an argv list")]
    command = service["command"]
    if not command or not all(isinstance(item, str) and item for item in command):
        return [result("manifest.command", "service-manifest", "failed",
                        error="service.command contains an invalid argument")]
    host = service.get("host", "127.0.0.1")
    port = service.get("port", 8000)
    if not isinstance(host, str) or not host or not isinstance(port, int) or not 1 <= port <= 65535:
        return [result("manifest.network", "service-manifest", "failed",
                        error="service.host and service.port are invalid")]
    endpoints = service.get("endpoints", {})
    if endpoints is not None and not isinstance(endpoints, dict):
        return [result("manifest.endpoints", "service-manifest", "failed",
                        error="service.endpoints must be a mapping")]
    metrics_format = service.get("metrics_format", "prometheus")
    if metrics_format not in ("prometheus", "json"):
        return [result("manifest.metrics_format", "service-manifest", "failed",
                        error="service.metrics_format must be prometheus or json")]
    if metrics_format == "json":
        paths = service.get("metrics_paths")
        metric_types = service.get("metrics_types")
        if not isinstance(paths, dict) or not paths:
            return [result("manifest.metrics_paths", "service-manifest", "failed",
                            error="JSON metrics require service.metrics_paths")]
        if not isinstance(metric_types, dict):
            return [result("manifest.metrics_types", "service-manifest", "failed",
                            error="JSON metrics require service.metrics_types")]
        required_paths = {"prompt_tokens", "generation_tokens", "ttft", "tpot"}
        missing_paths = sorted(required_paths - set(paths))
        if missing_paths:
            return [result("manifest.metrics_paths", "service-manifest", "failed",
                            error=f"JSON metrics are missing semantic paths: {missing_paths}")]
        missing_types = sorted(required_paths - set(metric_types))
        if missing_types:
            return [result("manifest.metrics_types", "service-manifest", "failed",
                            error=f"JSON metrics are missing semantic types: {missing_types}")]
        invalid_types = {
            name: value for name, value in metric_types.items()
            if value not in JSON_METRIC_TYPES
        }
        if invalid_types:
            return [result("manifest.metrics_types", "service-manifest", "failed",
                            error=f"JSON metrics have invalid types: {invalid_types}")]
        wrong_types = {
            name: (metric_types[name], expected)
            for name, expected in REQUIRED_JSON_METRIC_TYPES.items()
            if metric_types.get(name) != expected
        }
        if wrong_types:
            return [result("manifest.metrics_types", "service-manifest", "failed",
                            error=f"JSON metrics have incompatible semantic types: {wrong_types}")]
        if set(paths) != set(metric_types):
            return [result("manifest.metrics_types", "service-manifest", "failed",
                            error="service.metrics_paths and metrics_types must declare the same names")]
        path_re = re.compile(r"^[^.]+(?:\.[^.]+)*$")
        if any(not isinstance(name, str) or not name or not isinstance(path, str) or
               not path or not path_re.fullmatch(path)
               for name, path in paths.items()):
            return [result("manifest.metrics_paths", "service-manifest", "failed",
                            error="service.metrics_paths must map names to nonempty dot paths")]
    return [result(
        "manifest.command",
        "service-manifest",
        "passed",
        observed={"command": command, "service_root": str(service_root), "host": host, "port": port},
    )]


def check_feature_declarations(
    manifest: dict[str, Any],
    required: set[str],
    disabled: set[str],
) -> list[dict[str, Any]]:
    feature_data = manifest.get("features") or {}
    declared = feature_data.get("supported", []) if isinstance(feature_data, dict) else None
    if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
        return [result("manifest.features", "service-manifest", "failed",
                        error="features.supported must be a list of feature names")]
    declared_set = set(declared)
    missing = sorted(required - declared_set)
    overlap = sorted(disabled & declared_set)
    status = "passed" if not missing and not overlap else "failed"
    return [result(
        "manifest.features",
        "service-manifest",
        status,
        expected={"required": sorted(required), "disabled": sorted(disabled)},
        observed={"declared": sorted(declared_set), "missing": missing, "disabled_overlap": overlap},
        error="manifest feature declarations do not satisfy the input spec" if status == "failed" else None,
    )]


def check_help(
    command: list[str],
    cwd: Path,
    flags: tuple[str, ...] | None = None,
    env_script: Path | None = None,
) -> list[dict[str, Any]]:
    if flags is None:
        contract_path = Path(__file__).resolve().parents[2] / "contracts" / "serving_contract.yaml"
        flags = tuple(load_yaml(contract_path)["required_cli_flags"])
    argv = [*command, "--help"]
    if env_script is not None:
        shell_command = f"source {shlex.quote(str(env_script))} && exec {shlex.join(argv)}"
        argv = ["bash", "-c", shell_command]
    try:
        completed = subprocess.run(
            argv,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return [result("cli.help", "cli-contract", "failed", error=exc)]

    output = completed.stdout + "\n" + completed.stderr
    missing = [
        flag for flag in flags
        if not re.search(rf"(?<![\w-]){re.escape(flag)}(?![\w-])", output)
    ]
    status = "passed" if completed.returncode == 0 and not missing else "failed"
    return [result(
        "cli.required_flags",
        "cli-contract",
        status,
        expected={"flags": list(flags)},
        observed={"returncode": completed.returncode, "missing": missing},
        error="required CLI flags are missing" if missing else None,
    )]
