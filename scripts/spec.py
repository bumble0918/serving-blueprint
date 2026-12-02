"""Validation for the standalone Serving Blueprint task input."""

from pathlib import Path

from scripts.evidence import integer, nonempty, number

SLO_METRICS = {
    "p95_ttft_ms": ("ttft", "p95"),
    "p95_tpot_ms": ("tpot", "p95"),
    "min_output_tokens_per_s": ("output_tokens_per_s", None),
}


def load_spec(path):
    import yaml

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("spec must be a mapping with schema: 1")
    return data


def distinct_list(value, label, validate):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{label}: expected a nonempty list")
    items = [validate(item, label) for item in value]
    if len(set(items)) != len(items):
        raise ValueError(f"{label}: duplicate entries")
    return items


def performance_points(spec):
    """Expand the frozen matrix into (case ID, concurrency) points."""
    workload = spec["workload"]
    max_len = spec["deployment"]["max_model_len"]
    max_seqs = spec["deployment"]["max_num_seqs"]
    points = {}
    for section in ("performance_cases", "capacity_cases"):
        rows = workload[section] if section == "performance_cases" else workload.get(section, [])
        if not isinstance(rows, list) or (section == "performance_cases" and not rows):
            raise ValueError(f"workload.{section}: expected a list of cases")
        seen = set()
        for row in rows:
            name = nonempty(row["id"], f"{section}.id")
            if name in seen:
                raise ValueError(f"{section}: duplicate case {name}")
            seen.add(name)
            prompt = integer(row["prompt_tokens"], f"{name}.prompt_tokens")
            output = integer(row["output_tokens"], f"{name}.output_tokens")
            if prompt + output > max_len:
                raise ValueError(f"{name}: input and output exceed max_model_len")
            concurrency = row["concurrency"]
            if section == "capacity_cases" and type(concurrency) is int:
                concurrency = [concurrency]
            for size in distinct_list(concurrency, f"{name}.concurrency", integer):
                if size > max_seqs:
                    raise ValueError(f"{name}: concurrency exceeds max_num_seqs")
                if section == "performance_cases":
                    points[name, size] = (prompt, output)
    return points


def validate_spec(spec, path):
    task, model, deployment = (spec[key] for key in ("task", "model", "deployment"))
    mode = task["mode"]
    if mode not in ("generate", "optimize"):
        raise ValueError("task.mode must be generate or optimize")
    base = path.resolve().parent
    model_root = base / nonempty(model["model_root"], "model.model_root")
    env_script = base / nonempty(deployment["pypto_env_script"], "deployment.pypto_env_script")
    if not model_root.is_dir() or not env_script.is_file():
        raise ValueError("model.model_root and deployment.pypto_env_script must exist")
    nonempty(deployment["device_assignment"], "deployment.device_assignment")
    if mode == "optimize":
        source = spec["existing_service"]
        source_root = base / nonempty(source["source_root"], "existing_service.source_root")
        if not source_root.is_dir():
            raise ValueError("existing_service.source_root must be a directory")
        nonempty(source["source_revision"], "existing_service.source_revision")
        command = source["command"]
        if not isinstance(command, list) or not command:
            raise ValueError("existing_service.command must be a nonempty argv list")
        for argument in command:
            nonempty(argument, "existing_service.command argument")
        if "/" in command[0] and not (source_root / command[0]).is_file():
            raise ValueError("existing_service.command launcher does not exist")

    for key in ("tp", "dp", "ep"):
        integer(deployment.get(key, 1), f"deployment.{key}")
    for key in ("max_model_len", "max_num_batched_tokens", "max_num_seqs"):
        integer(deployment[key], f"deployment.{key}")
    threshold = integer(deployment["long_prefill_token_threshold"], "deployment.long_prefill_token_threshold", minimum=0)
    if threshold > deployment["max_model_len"]:
        raise ValueError("long_prefill_token_threshold exceeds max_model_len")
    if "port" in deployment and integer(deployment["port"], "deployment.port") > 65535:
        raise ValueError("deployment.port exceeds 65535")

    batch_sizes = distinct_list(model["execution_batch_sizes"], "model.execution_batch_sizes", integer)
    if max(batch_sizes) > deployment["max_num_seqs"]:
        raise ValueError("execution_batch_sizes exceed max_num_seqs")
    execution = model["execution_mode"]
    if execution not in ("unified", "separate"):
        raise ValueError("model.execution_mode must be unified or separate")
    features = spec["features"]
    seen = set()
    for key in ("required", "optional", "disabled"):
        values = features.get(key, [])
        if not isinstance(values, list):
            raise ValueError(f"features.{key} must be a list")
        for value in values:
            nonempty(value, f"features.{key}")
            if value in seen:
                raise ValueError(f"Conflicting or duplicate feature: {value}")
            seen.add(value)
    required = set(features["required"])
    if ("mixed-prefill-decode" in required) != (execution == "unified"):
        raise ValueError("mixed-prefill-decode must match model.execution_mode")
    for key, feature in (("tp", "tensor-parallelism"), ("dp", "data-parallelism"), ("ep", "expert-parallelism")):
        if (feature in required) != (deployment.get(key, 1) > 1):
            raise ValueError(f"{feature} must match deployment.{key}")

    speculative = spec.get("speculative", {})
    enabled = speculative.get("enabled", False)
    if type(enabled) is not bool or ("speculative-decoding" in required) != enabled:
        raise ValueError("speculative.enabled must match required speculative-decoding")
    if enabled:
        nonempty(speculative.get("method"), "speculative.method")
        integer(speculative.get("num_speculative_tokens"), "speculative.num_speculative_tokens")

    performance_points(spec)
    workload = spec["workload"]
    for key in ("requests_per_point", "repetitions"):
        integer(workload[key], f"workload.{key}")
    integer(workload["warmup_requests"], "workload.warmup_requests", minimum=0)
    sampling = workload["sampling"]
    index = integer(workload["performance_sampling_index"], "performance_sampling_index", minimum=0)
    if not isinstance(sampling, list) or index >= len(sampling) or any(not isinstance(row, dict) for row in sampling):
        raise ValueError("performance_sampling_index must select a workload.sampling mapping")
    perf = spec["performance"]
    nonempty(perf["baseline"], "performance.baseline")
    number(perf["max_slowdown"], "performance.max_slowdown", positive=True)
    metrics = distinct_list(perf["required_metrics"], "performance.required_metrics", nonempty)
    if not {"ttft", "tpot"} <= set(metrics):
        raise ValueError("performance.required_metrics must include ttft and tpot")
    distinct_list(perf["latency_statistics"], "performance.latency_statistics", nonempty)
    for key, value in workload.get("slo", {}).items():
        if key not in SLO_METRICS:
            raise ValueError(f"Unsupported SLO: {key}")
        if value is not None:
            number(value, f"workload.slo.{key}", positive=True)

    accuracy = spec["accuracy"]
    nonempty(accuracy["dataset_config"], "accuracy.dataset_config")
    nonempty(accuracy.get("split", "test"), "accuracy.split")
    number(accuracy["score_threshold_percent"], "accuracy.score_threshold_percent", maximum=100)
    if integer(accuracy["max_out_len"], "accuracy.max_out_len") > deployment["max_model_len"]:
        raise ValueError("accuracy.max_out_len exceeds max_model_len")
    if integer(accuracy["client_concurrency"], "accuracy.client_concurrency") > deployment["max_num_seqs"]:
        raise ValueError("accuracy.client_concurrency exceeds max_num_seqs")
    name = nonempty(deployment["served_model_name"], "deployment.served_model_name")
    target = Path(nonempty(spec["delivery"]["output_dir"], "delivery.output_dir"))
    if name in (".", "..") or "/" in name or "\\" in name or target.name != f"pypto-serving-{name}":
        raise ValueError("delivery.output_dir must end with pypto-serving-{served_model_name}")
    return {
        "task_mode": mode, "model_root": str(model_root), "model_root_exists": True,
        "pypto_env_script": str(env_script), "pypto_env_script_exists": True,
        "device_assignment": deployment["device_assignment"],
    }
