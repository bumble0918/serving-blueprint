#!/usr/bin/env python3
"""Compare validated measurements only when their experiment context matches.

Usage:
    python scripts/compare_results.py --baseline before.json --candidate after.json

Each input is a JSON object with a nonempty ``records`` list. A record contains
``case`` (unique, nonempty string), ``source`` (revision or source hash),
``comparison`` (object), ``validation`` (object with ``passed: true``), and
``samples_us`` (positive, finite numbers). The comparison object must include:

    scope, workload, inputs, reference, acceptance, platform, device, toolchain,
    metric, unit, warmup, cache_policy

``unit`` must be ``"us"`` and ``warmup`` must be a nonnegative integer. Other
required fields may use strings or structured JSON, but cannot be null or
empty. Record the actual device identity, complete toolchain revisions,
input/fixture identities, correctness reference, and acceptance thresholds.

The complete comparison objects must match, including any additional fields.
Object key order is ignored, but scalar types are compared strictly. Keep
optimization knobs such as tile size, worker count, scheduling, and source
revision outside ``comparison``: these are the intended independent variables.
Place any condition that must be held constant inside ``comparison`` instead.

Case sets and sample counts must match. All records are validated before any
speedup is emitted. Speedup is median baseline latency / median candidate
latency. Median, p10, and p90 use linear interpolation: for sorted samples x,
the quantile at p is x[floor(h)] + (x[ceil(h)] - x[floor(h)]) * (h - floor(h)),
where h = (len(x) - 1) * p. No aggregate speedup is inferred across workloads.

This program uses only the Python standard library. It does not run kernels,
modify measurement inputs, contact services, or choose benchmark parameters.
"""

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path


REQUIRED_CONTEXT = (
    "scope",
    "workload",
    "inputs",
    "reference",
    "acceptance",
    "platform",
    "device",
    "toolchain",
    "metric",
    "unit",
    "warmup",
    "cache_policy",
)


class MeasurementError(ValueError):
    """An input is invalid or the experiments cannot be compared."""


def reject_constant(value):
    raise MeasurementError("nonstandard JSON numeric constant: " + value)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MeasurementError("duplicate JSON object key: " + repr(key))
        result[key] = value
    return result


def is_present(value):
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (dict, list)):
        return bool(value)
    return True


def validate_json_numbers(value, location):
    """Reject JSON numbers that overflow even when nested in metadata."""
    if type(value) in (int, float):
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            raise MeasurementError(location + ": number is not finite")
    elif isinstance(value, dict):
        for key, item in value.items():
            validate_json_numbers(item, location + "." + key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            validate_json_numbers(item, "{}[{}]".format(location, index))


def load_records(path, label):
    try:
        with path.open("r", encoding="utf-8") as handle:
            document = json.load(
                handle,
                parse_constant=reject_constant,
                object_pairs_hook=unique_object,
            )
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise MeasurementError("{}: {}".format(label, error)) from error
    validate_json_numbers(document, label)
    if not isinstance(document, dict):
        raise MeasurementError(label + ": root must be an object")
    records = document.get("records")
    if not isinstance(records, list) or not records:
        raise MeasurementError(label + ": records must be a nonempty list")

    indexed = {}
    for index, record in enumerate(records):
        location = "{}.records[{}]".format(label, index)
        if not isinstance(record, dict):
            raise MeasurementError(location + ": record must be an object")
        case = record.get("case")
        if not isinstance(case, str) or not case.strip():
            raise MeasurementError(location + ": case must be a nonempty string")
        location += " (" + case + ")"
        if case in indexed:
            raise MeasurementError(location + ": duplicate case")
        source = record.get("source")
        if not isinstance(source, str) or not source.strip():
            raise MeasurementError(location + ": source must be a nonempty string")
        context = record.get("comparison")
        if not isinstance(context, dict):
            raise MeasurementError(location + ": comparison must be an object")
        for field in REQUIRED_CONTEXT:
            if field not in context or not is_present(context[field]):
                raise MeasurementError(
                    location + ": missing or empty comparison." + field
                )
        if context["unit"] != "us":
            raise MeasurementError(location + ': comparison.unit must be "us"')
        if type(context["warmup"]) is not int or context["warmup"] < 0:
            raise MeasurementError(
                location + ": comparison.warmup must be a nonnegative integer"
            )
        validation = record.get("validation")
        if not isinstance(validation, dict) or validation.get("passed") is not True:
            raise MeasurementError(location + ": validation.passed must be true")
        samples = record.get("samples_us")
        if not isinstance(samples, list) or not samples:
            raise MeasurementError(location + ": samples_us must be a nonempty list")
        for sample_index, sample in enumerate(samples):
            if type(sample) not in (int, float) or sample <= 0:
                raise MeasurementError(
                    "{}: samples_us[{}] must be a positive finite number".format(
                        location, sample_index
                    )
                )
        indexed[case] = record
    return indexed


def first_difference(before, after, path="comparison"):
    if type(before) is not type(after):
        return path + " (different types)"
    if isinstance(before, dict):
        if set(before) != set(after):
            return path + " (different fields)"
        for key in sorted(before):
            difference = first_difference(before[key], after[key], path + "." + key)
            if difference:
                return difference
    elif isinstance(before, list):
        if len(before) != len(after):
            return path + " (different lengths)"
        for index, (left, right) in enumerate(zip(before, after)):
            difference = first_difference(left, right, "{}[{}]".format(path, index))
            if difference:
                return difference
    elif before != after:
        return path
    return None


def quantile(sorted_samples, probability):
    position = (len(sorted_samples) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    left = sorted_samples[lower]
    right = sorted_samples[upper]
    return float(left + (right - left) * (position - lower))


def compare(before_records, after_records):
    if set(before_records) != set(after_records):
        missing = sorted(set(before_records) - set(after_records))
        extra = sorted(set(after_records) - set(before_records))
        raise MeasurementError(
            "case sets differ: missing from candidate={}, extra in candidate={}".format(
                missing, extra
            )
        )
    for case in sorted(before_records):
        before = before_records[case]
        after = after_records[case]
        difference = first_difference(before["comparison"], after["comparison"])
        if difference:
            raise MeasurementError("{}: mismatch at {}".format(case, difference))
        if len(before["samples_us"]) != len(after["samples_us"]):
            raise MeasurementError(case + ": measurement sample counts differ")

    records = []
    for case in sorted(before_records):
        before = before_records[case]
        after = after_records[case]
        before_samples = sorted(before["samples_us"])
        after_samples = sorted(after["samples_us"])
        before_median = quantile(before_samples, 0.5)
        after_median = quantile(after_samples, 0.5)
        speedup = before_median / after_median
        if not math.isfinite(speedup) or speedup <= 0:
            raise MeasurementError(case + ": speedup is outside finite numeric range")
        records.append(
            {
                "case": case,
                "baseline_source": before["source"],
                "candidate_source": after["source"],
                "rounds": len(before_samples),
                "before_median_us": before_median,
                "after_median_us": after_median,
                "speedup": speedup,
                "before_p10_us": quantile(before_samples, 0.1),
                "before_p90_us": quantile(before_samples, 0.9),
                "after_p10_us": quantile(after_samples, 0.1),
                "after_p90_us": quantile(after_samples, 0.9),
                "comparison": before["comparison"],
            }
        )
    return {
        "schema_version": 1,
        "summary": {
            "cases": len(records),
            "speedup_definition": "baseline median / candidate median",
            "quantile_method": "linear interpolation at (n - 1) * p",
        },
        "records": records,
    }


def write_output(path, output):
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=str(path.parent), delete=False
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(output)
        os.replace(str(temporary_path), str(path))
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="write JSON here instead of stdout")
    args = parser.parse_args(argv)
    try:
        if args.output is not None and args.output.resolve() in (
            args.baseline.resolve(),
            args.candidate.resolve(),
        ):
            raise MeasurementError("output must differ from measurement input files")
        before = load_records(args.baseline, "baseline")
        after = load_records(args.candidate, "candidate")
        result = compare(before, after)
        output = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output is None:
            sys.stdout.write(output)
        else:
            write_output(args.output, output)
    except (MeasurementError, OSError, ValueError) as error:
        print("comparison rejected: " + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
