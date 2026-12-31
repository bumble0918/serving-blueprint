import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from validation.accuracy.run_accuracy import check_accuracy
from validation.delivery.validate_delivery import check_package
from scripts.evidence import PRODUCTION_FILES, load_spec, sha256
from validation.performance.compare_performance import compare
from validation.serving.behavior_evidence import check_behavior
from validation.serving.cli_checks import (
    add_deployment_flags,
    add_parallel_flags,
    check_feature_declarations,
    check_manifest,
)
from validation.serving.common import feature_set, required_serving_probes
from validation.serving.http_checks import HttpResponse, check_chat
from validation.serving.metrics_checks import (
    check_json_metric_deltas,
    check_json_metric_paths,
    check_metric_deltas,
)
from validation.serving.profile_checks import check_features

ROOT = Path(__file__).resolve().parents[1]
SPEC_HASH = "a" * 64
PACKAGE_HASH = "b" * 64
IDENTITY = {"spec_sha256": SPEC_HASH, "package_sha256": PACKAGE_HASH}


class ValidationTests(unittest.TestCase):
    def test_qwen_chat_contracts_are_declared(self):
        contract = load_spec(ROOT / "validation/serving/contract.yaml")
        self.assertEqual(
            contract["features"]["chat-output-budget"]["behavior_cases"],
            ["chat_output_budget_context"],
        )
        self.assertEqual(
            contract["features"]["protocol-compatibility"]["behavior_cases"],
            [
                "unknown_extension_fields",
                "unsupported_field_values",
                "legacy_budget_precedence",
            ],
        )
        qwen_case = (ROOT / "experiments/serving/qwen38-api-compatibility.md").read_text()
        self.assertIn("co-agent-serving/Qwen3.8-27B", qwen_case)
        for scenario in ("model-generation", "model-adaption", "serving-optimization"):
            with self.subTest(scenario=scenario):
                spec = load_spec(ROOT / "scenarios" / scenario / "input_spec.yaml")
                self.assertIn("chat-output-budget", spec["features"]["required"])

    def test_chat_budget_documents_legacy_field_precedence(self):
        api = (ROOT / "domains/serving-system-design/architecture/api.md").read_text()
        case = (ROOT / "experiments/serving/chat-output-budget-and-context.md").read_text()
        self.assertIn("max_completion_tokens", api)
        self.assertIn("max_tokens", api)
        self.assertIn("优先级或拒绝策略", api)
        self.assertIn("co-agent-serving/Qwen3.8-27B", case)

    def test_behavior_evidence_rejects_non_mapping_cases_and_reports_invalid_status(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "case.json"
            artifact.write_text("{}")
            contract = {"features": {"feature": {"behavior_cases": []}}}
            report = root / "behavior.json"
            report.write_text(json.dumps({"identity": IDENTITY, "features": {
                "feature": {"status": "passed", "case_id": "case", "cases": None,
                             "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}]}
            }}))
            with self.assertRaisesRegex(ValueError, "cases must be a mapping"):
                check_behavior({"feature"}, report, IDENTITY, root / "package", contract)
            report.write_text(json.dumps({"identity": IDENTITY, "features": {
                "feature": {"status": "passed", "case_id": "case", "cases": {"case": "bad"},
                             "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}]}
            }}))
            check = check_behavior({"feature"}, report, IDENTITY, root / "package", contract)[0]
            self.assertEqual(check["status"], "failed")
            self.assertEqual(check["observed"]["invalid_cases"], ["case"])

    def test_model_adaption_spec_integrates_with_serving_cli_checks(self):
        spec = load_spec(ROOT / "scenarios/model-adaption/input_spec.yaml")
        contract = load_spec(ROOT / "validation/serving/contract.yaml")
        command, parallel_sizes = add_parallel_flags(
            ["./run.sh"], spec["deployment"], contract["parallel_cli_flags"],
        )
        command = add_deployment_flags(command, spec["deployment"])
        self.assertEqual(
            parallel_sizes,
            {"--tensor-parallel-size": 4, "--data-parallel-size": 4, "--expert-parallel-size": 16},
        )
        self.assertIn("--max-model-len", command)
        self.assertIn("32768", command)
        self.assertIn("--max-num-seqs", command)
        self.assertIn("128", command)
        required, _, disabled = feature_set(spec)
        manifest = {"features": {"supported": sorted(required)}}
        checks = check_feature_declarations(manifest, required, disabled)
        self.assertTrue(all(item["status"] == "passed" for item in checks))

    def test_deployment_flags_reject_a_conflicting_manifest(self):
        with self.assertRaisesRegex(ValueError, "conflicts"):
            add_deployment_flags(["./run.sh", "--max-num-batched-tokens=32"],
                                 {"max_num_batched_tokens": 2048})

    def test_http_probes_require_generation_and_sse_completion(self):
        headers = {"Content-Type": "text/event-stream"}
        with patch("validation.serving.http_checks.request", return_value=HttpResponse(200, {}, b"hello")):
            self.assertEqual(check_chat("http://localhost", {}, stream=False)["status"], "failed")
        with patch("validation.serving.http_checks.request", return_value=HttpResponse(200, headers, b"data: [DONE]\n\n")):
            self.assertEqual(check_chat("http://localhost", {}, stream=True)["status"], "failed")
        content = json.dumps({"choices": [{"delta": {"content": "hello"}, "finish_reason": "stop"}]})
        body = f"data: {content}\n\ndata: [DONE]\n\n".encode()
        with patch("validation.serving.http_checks.request", return_value=HttpResponse(200, headers, body)):
            self.assertEqual(check_chat("http://localhost", {}, stream=True)["status"], "passed")

    def test_unrelated_metrics_do_not_satisfy_latency_observability(self):
        contract = load_spec(ROOT / "validation/serving/contract.yaml")
        checks = check_metric_deltas("unrelated 1\n", "unrelated 2\n", contract)
        self.assertEqual(checks["status"], "failed")

    def test_json_metrics_require_declared_paths_and_check_counter_deltas(self):
        manifest = {
            "schema": 1,
            "service": {
                "command": ["./run.sh"],
                "metrics_format": "json",
                "metrics_paths": {
                    "prompt_tokens": "counters.prompt",
                    "generation_tokens": "counters.output",
                    "ttft": "timing.ttft",
                    "tpot": "timing.tpot",
                },
                "metrics_types": {
                    "prompt_tokens": "counter",
                    "generation_tokens": "counter",
                    "ttft": "gauge",
                    "tpot": "gauge",
                },
            },
        }
        self.assertEqual(check_manifest(manifest, ROOT)[0]["status"], "passed")
        paths = manifest["service"]["metrics_paths"]
        before = json.dumps({"counters": {"prompt": 1, "output": 2},
                             "timing": {"ttft": 3.0, "tpot": 4.0}})
        after = json.dumps({"counters": {"prompt": 3, "output": 5},
                            "timing": {"ttft": 3.5, "tpot": 4.5}})
        self.assertEqual(check_json_metric_paths(after, paths)["status"], "passed")
        self.assertEqual(check_json_metric_deltas(before, after, paths)["status"], "passed")
        invalid_tpot = json.dumps({"counters": {"prompt": 3, "output": 3},
                                   "timing": {"ttft": 3.5, "tpot": "invalid"}})
        self.assertEqual(check_json_metric_deltas(before, invalid_tpot, paths)["status"], "failed")
        null_timing = json.dumps({"counters": {"prompt": 1, "output": 1},
                                  "timing": {"ttft": None, "tpot": None}})
        self.assertEqual(check_json_metric_deltas(
            json.dumps({"counters": {"prompt": 0, "output": 0},
                        "timing": {"ttft": None, "tpot": None}}),
            null_timing, paths)["status"], "failed")
        invalid = {"schema": 1, "service": {"command": ["./run.sh"], "metrics_format": "json"}}
        self.assertEqual(check_manifest(invalid, ROOT)[0]["status"], "failed")
        missing_types = {"schema": 1, "service": {
            "command": ["./run.sh"], "metrics_format": "json",
            "metrics_paths": paths,
        }}
        self.assertEqual(check_manifest(missing_types, ROOT)[0]["status"], "failed")

    def test_json_metrics_reject_zero_latency_and_missing_required_counter_paths(self):
        paths = {"prompt_tokens": "c.prompt", "generation_tokens": "c.generation",
                 "ttft": "g.ttft", "tpot": "g.tpot"}
        types = {"prompt_tokens": "counter", "generation_tokens": "counter",
                 "ttft": "gauge", "tpot": "gauge"}
        before = json.dumps({"c": {"prompt": 1, "generation": 1}})
        after = json.dumps({"c": {"prompt": 2, "generation": 2},
                            "g": {"ttft": 0, "tpot": 0}})
        self.assertEqual(check_json_metric_deltas(before, after, paths, types)["status"], "failed")
        self.assertEqual(check_json_metric_deltas(before, after, {
            "generation_tokens": "c.generation", "ttft": "g.ttft", "tpot": "g.tpot"}, types)["status"], "failed")

    def test_json_metrics_allow_first_emitted_gauge_and_require_tpot_for_multiple_tokens(self):
        paths = {"prompt_tokens": "c.prompt", "generation_tokens": "c.generation",
                 "ttft": "g.ttft", "tpot": "g.tpot"}
        before = json.dumps({"c": {"prompt": 0, "generation": 0}})
        one_token = json.dumps({"c": {"prompt": 3, "generation": 1},
                                "g": {"ttft": 1.5, "tpot": None}})
        many_tokens = json.dumps({"c": {"prompt": 3, "generation": 3},
                                  "g": {"ttft": 1.5, "tpot": None}})
        self.assertEqual(check_json_metric_deltas(before, one_token, paths)["status"], "passed")
        one_token_zero_tpot = json.dumps({"c": {"prompt": 3, "generation": 1},
                                          "g": {"ttft": 1.5, "tpot": 0}})
        self.assertEqual(check_json_metric_deltas(before, one_token_zero_tpot, paths)["status"], "passed")
        self.assertEqual(check_json_metric_deltas(before, many_tokens, paths)["status"], "failed")
        nan_tpot = json.dumps({"c": {"prompt": 3, "generation": 3},
                               "g": {"ttft": 1.5, "tpot": "NaN"}})
        self.assertEqual(check_json_metric_deltas(before, nan_tpot, paths)["status"], "failed")

    def test_json_manifest_validates_custom_paths_and_types(self):
        paths = {"prompt_tokens": "c.prompt", "generation_tokens": "c.generation",
                 "ttft": "g.ttft", "tpot": "g.tpot", "custom": "g..value"}
        types = {"prompt_tokens": "counter", "generation_tokens": "counter",
                 "ttft": "gauge", "tpot": "gauge", "custom": "gauge"}
        manifest = {"schema": 1, "service": {"command": ["./run.sh"],
                    "metrics_format": "json", "metrics_paths": paths, "metrics_types": types}}
        self.assertEqual(check_manifest(manifest, ROOT)[0]["status"], "failed")

    def test_delivery_probe_selection_matches_json_metrics_reports(self):
        required = {"http", "sse", "ttft-tpot-observability"}
        probes = required_serving_probes(required, "json")
        self.assertIn("metrics.json.fields", probes)
        self.assertIn("metrics.json.deltas", probes)
        self.assertNotIn("metrics.families", probes)

    def test_trace_event_alone_is_not_feature_evidence(self):
        contract = load_spec(ROOT / "validation/serving/contract.yaml")
        features = {"chunked-prefill", "paged-attention"}
        with TemporaryDirectory() as directory:
            root = Path(directory)
            trace = root / "trace.json"
            trace.write_text(json.dumps({"traceEvents": [{"name": "prefill chunk", "args": {"ran": False}}]}))
            self.assertEqual(check_features(trace, features, contract)[0]["status"], "observed")
            self.assertEqual(
                [check["status"] for check in check_behavior(features, None, IDENTITY, root / "package")],
                ["inconclusive", "inconclusive"],
            )
            report = root / "behavior.json"
            report.write_text(json.dumps({"identity": IDENTITY, "features": {
                feature: {"status": "passed", "case_id": feature,
                          "artifacts": [{"path": trace.name, "sha256": sha256(trace)}]}
                for feature in features
            }}))
            self.assertTrue(all(
                item["status"] == "passed" for item in check_behavior(features, report, IDENTITY, root / "package")
            ))
            trace.write_text("{}")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                check_behavior(features, report, IDENTITY, root / "package")

    def test_behavior_evidence_checks_feature_cases_when_declared(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "tool-calling.json"
            artifact.write_text("{}")
            report = root / "behavior.json"
            report.write_text(json.dumps({"identity": IDENTITY, "features": {
                "tool-calling": {
                    "status": "passed", "case_id": "roundtrip",
                    "cases": {"non_stream_tool_call": "passed"},
                    "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}],
                },
            }}))
            contract = {"features": {"tool-calling": {
                "behavior_cases": ["non_stream_tool_call", "stream_tool_call"],
            }}}
            checks = check_behavior({"tool-calling"}, report, IDENTITY, root / "package", contract)
            self.assertEqual(checks[0]["status"], "inconclusive")
            self.assertEqual(checks[0]["observed"]["missing_cases"], ["stream_tool_call"])

    def test_inconclusive_behavior_case_downgrades_feature_status(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "tool-calling.json"
            artifact.write_text("{}")
            report = root / "behavior.json"
            report.write_text(json.dumps({"identity": IDENTITY, "features": {
                "tool-calling": {
                    "status": "passed", "case_id": "roundtrip",
                    "cases": {"non_stream_tool_call": "inconclusive"},
                    "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}],
                },
            }}))
            contract = {"features": {"tool-calling": {
                "behavior_cases": ["non_stream_tool_call"],
            }}}
            checks = check_behavior({"tool-calling"}, report, IDENTITY, root / "package", contract)
            self.assertEqual(checks[0]["status"], "inconclusive")
            self.assertEqual(checks[0]["observed"]["inconclusive_cases"], ["non_stream_tool_call"])

    def test_benchmark_validates_matrix_and_latency_ranges(self):
        spec = load_spec(ROOT / "scenarios/serving-optimization/input_spec.yaml")
        spec["workload"]["performance_cases"] = [spec["workload"]["performance_cases"][0]]
        spec["workload"]["performance_cases"][0]["concurrency"] = [1]
        spec["workload"]["repetitions"] = 1
        spec["workload"]["slo"]["p95_tpot_ms"] = 3
        baseline = {
            "identity": {"spec_sha256": SPEC_HASH}, "engine": "vllm-ascend",
            "engine_version": spec["performance"]["baseline_version"], "workload_sha256": "c" * 64,
            "profiling_enabled": False, "cases": [
                {"id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128, "rounds": [
                    {"warmup_requests": 10, "successful_requests": 50, "failed_requests": 0,
                     "ttft": {"p50": 5, "p95": 6}, "tpot": {"p50": 2, "p95": 3}},
                ]},
            ],
        }
        candidate = {**copy.deepcopy(baseline), "identity": IDENTITY, "engine": "pypto"}
        self.assertTrue(compare(baseline, candidate, spec, SPEC_HASH)["passed"])
        candidate["cases"][0]["rounds"][0]["ttft"]["p95"] = -1
        with self.assertRaisesRegex(ValueError, "invalid numeric value"):
            compare(baseline, candidate, spec, SPEC_HASH)
        candidate["cases"].clear()
        with self.assertRaisesRegex(ValueError, "Missing benchmark points"):
            compare(baseline, candidate, spec, SPEC_HASH)

    def test_accuracy_requires_the_full_split(self):
        spec = load_spec(ROOT / "scenarios/serving-optimization/input_spec.yaml")
        result = {
            "identity": IDENTITY, "dataset_config": spec["accuracy"]["dataset_config"],
            "dataset_revision": "frozen-dataset", "split": "test",
            "expected_samples": 100, "scored_samples": 100, "request_errors": 0, "accuracy_score_percent": 95,
        }
        self.assertTrue(check_accuracy(result, spec, SPEC_HASH)["passed"])
        result["scored_samples"] = 12
        with self.assertRaisesRegex(ValueError, "entire split"):
            check_accuracy(result, spec, SPEC_HASH)
        with self.assertRaises(KeyError):
            check_accuracy({"accuracy_score_percent": 99}, spec, SPEC_HASH)

    def test_package_whitelist_and_pin(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "pypto-serving-test"
            for name in PRODUCTION_FILES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            (root / "pypto.pin").write_text("c" * 40 + "\n")
            (root / "run.sh").chmod(0o755)
            digest, pin = check_package(root, "test")
            self.assertEqual(len(digest), 64)
            self.assertEqual(pin, "c" * 40)
            pycache = root / "serving/__pycache__/api.pyc"
            pycache.parent.mkdir(parents=True, exist_ok=True)
            pycache.touch()
            with self.assertRaisesRegex(ValueError, "Unexpected package entry"):
                check_package(root, "test")
            pycache.unlink()
            pycache.parent.rmdir()
            (root / "serving_manifest.yaml").touch()
            with self.assertRaisesRegex(ValueError, "Unexpected package entry"):
                check_package(root, "test")


if __name__ == "__main__":
    unittest.main()
