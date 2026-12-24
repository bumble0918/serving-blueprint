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
)
from validation.serving.common import feature_set
from validation.serving.http_checks import HttpResponse, check_chat
from validation.serving.metrics_checks import check_metric_deltas
from validation.serving.profile_checks import check_features

ROOT = Path(__file__).resolve().parents[1]
SPEC_HASH = "a" * 64
PACKAGE_HASH = "b" * 64
IDENTITY = {"spec_sha256": SPEC_HASH, "package_sha256": PACKAGE_HASH}


class ValidationTests(unittest.TestCase):
    def test_model_incubation_spec_integrates_with_serving_cli_checks(self):
        spec = load_spec(ROOT / "scenarios/model-incubation/input_spec.yaml")
        contract = load_spec(ROOT / "contracts/serving_contract.yaml")
        deployment = spec["deployment"]
        command, parallel_sizes = add_parallel_flags(
            ["./run.sh"], deployment, contract["parallel_cli_flags"],
        )
        command = add_deployment_flags(command, deployment)
        self.assertEqual(
            parallel_sizes,
            {
                "--tensor-parallel-size": deployment["tp"],
                "--data-parallel-size": deployment["dp"],
                "--expert-parallel-size": deployment["ep"],
            },
        )
        self.assertIn("--max-model-len", command)
        self.assertIn(str(deployment["max_model_len"]), command)
        self.assertIn("--max-num-seqs", command)
        self.assertIn(str(deployment["max_num_seqs"]), command)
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
        contract = load_spec(ROOT / "contracts/serving_contract.yaml")
        checks = check_metric_deltas("unrelated 1\n", "unrelated 2\n", contract)
        self.assertEqual(checks["status"], "failed")

    def test_trace_event_alone_is_not_feature_evidence(self):
        contract = load_spec(ROOT / "contracts/serving_contract.yaml")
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

    def test_benchmark_validates_matrix_and_latency_ranges(self):
        spec = load_spec(ROOT / "scenarios/serving-optimization/input_spec.yaml")
        spec["workload"]["performance_cases"] = [spec["workload"]["performance_cases"][0]]
        spec["workload"]["performance_cases"][0]["concurrency"] = [1]
        spec["workload"]["repetitions"] = 1
        spec["workload"]["slo"]["p95_tpot_ms"] = 3
        baseline = {
            "identity": {"spec_sha256": SPEC_HASH}, "engine": spec["performance"]["baseline"],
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
