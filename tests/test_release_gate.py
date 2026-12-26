"""Core invariant tests for serving contracts, target adapters, preflight ACL, and release gate."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

from scripts.evidence import check_identity, directory_digest, sha256, verified_artifacts
from validation.negative_boundaries import append_negative_boundary, query_negative_boundaries
from validation.preflight import check_readonly_diff, check_spec_preflight
from validation.release_gate import validate_release
from validation.targets import (
    build_serving_identity,
    inspect_integrated_target,
    inspect_standalone_package,
    resolve_target_config,
)

ROOT = Path(__file__).resolve().parents[1]
COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
SPEC_HASH = "1" * 64
PKG_HASH = "2" * 64


def _write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _make_flexible_package(root: Path) -> Path:
    (root / "models/a3").mkdir(parents=True, exist_ok=True)
    (root / "models/a3/model.py").write_text("# model\n", encoding="utf-8")
    (root / "run.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (root / "run.sh").chmod(0o755)
    (root / "pypto.pin").write_text(COMMIT_A + "\n", encoding="utf-8")
    return root


def _make_serving_report(identity: dict, service_root: Path, *, include_cli: bool = False) -> dict:
    ids = ["manifest.command", "manifest.features", "runtime.start", "runtime.shutdown",
           "http.health", "http.models", "http.chat_completion"]
    if include_cli:
        ids.append("cli.required_flags")
    return {
        "schema": 1,
        "status": "passed",
        "metadata": {
            "scope": "runtime",
            "required_features": ["http"],
            "service_root": str(service_root),
            "identity": identity,
        },
        "checks": [{"id": cid, "status": "passed"} for cid in ids],
    }


def _make_replay(path: Path, identity: dict, service_root: Path) -> Path:
    raw = path.parent / "replay.log"
    raw.write_text("ok\n", encoding="utf-8")
    return _write_json(path, {
        "service_root": str(service_root),
        "identity": identity,
        "checks": {
            "generated_requests": True,
            "concurrent_requests": True,
            "state_continuation": True,
            "resources_released": True,
        },
        "artifacts": [{"path": raw.name, "sha256": sha256(raw)}],
    })


def _make_perf_run(
    identity: dict,
    *,
    engine: str,
    ttft_p90: float = 10.0,
    long_ttft_p90: float | None = None,
    workload_sha: str = "d" * 64,
    profiling_enabled: bool = False,
) -> dict:
    cases = [{
        "id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128,
        "rounds": [{
            "warmup_requests": 5, "successful_requests": 20, "failed_requests": 0,
            "ttft": {"p90": ttft_p90}, "tpot": {"p90": 2.0},
        }],
    }]
    if long_ttft_p90 is not None:
        cases.append({
            "id": "long", "concurrency": 2, "prompt_tokens": 512, "output_tokens": 128,
            "rounds": [{
                "warmup_requests": 5, "successful_requests": 20, "failed_requests": 0,
                "ttft": {"p90": long_ttft_p90}, "tpot": {"p90": 4.0},
            }],
        })
    return {
        "identity": identity, "engine": engine, "engine_version": "0.32",
        "workload_sha256": workload_sha, "profiling_enabled": profiling_enabled,
        "cases": cases,
    }


def _make_perf(path: Path, spec_hash: str, identity: dict, *, ttft_p90: float = 10.0, long_ttft_p90: float | None = None) -> Path:
    base = _make_perf_run({"spec_sha256": spec_hash}, engine="vllm-ascend",
                          ttft_p90=10.0, long_ttft_p90=30.0 if long_ttft_p90 is not None else None)
    cand = _make_perf_run(identity, engine="pypto", ttft_p90=ttft_p90, long_ttft_p90=long_ttft_p90)
    return _write_json(path, {"baseline": base, "candidate": cand})


def _make_accuracy(identity: dict, score: float = 95.0) -> dict:
    return {
        "identity": identity, "dataset_config": "ceval", "dataset_revision": "r1",
        "split": "test", "expected_samples": 100, "scored_samples": 100,
        "request_errors": 0, "accuracy_score_percent": score,
    }


def _v2_spec(target: dict, *, include_long: bool = False) -> dict:
    cases = [{"id": "short", "prompt_tokens": 128, "output_tokens": 128, "concurrency": [1]}]
    if include_long:
        cases.append({"id": "long", "prompt_tokens": 512, "output_tokens": 128, "concurrency": [2]})
    return {
        "schema": 2,
        "task": {"scenario": "serving-test"},
        "target": target,
        "deployment": {"served_model_name": "qwen3-8b", "max_model_len": 2048, "max_num_seqs": 8},
        "features": {"required": ["http"]},
        "workload": {
            "repetitions": 1, "requests_per_point": 20, "warmup_requests": 5,
            "performance_cases": cases, "slo": {"p95_ttft_ms": None},
        },
        "performance": {
            "baseline": "vllm-ascend", "baseline_version": "0.32",
            "required_metrics": ["ttft", "tpot"], "latency_statistics": ["p90"],
            "max_slowdown": 1.2,
        },
        "accuracy": {"dataset_config": "ceval", "split": "test", "score_threshold_percent": 90.0},
    }


def _run_module(module: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=str(ROOT), env=dict(os.environ), text=True, capture_output=True, timeout=30, check=False,
    )


class ReleaseGateTests(unittest.TestCase):
    def test_packaging_profiles_and_artifact_guards(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = _make_flexible_package(root / "custom-svc")
            (pkg / "requirements.txt").write_text("pypto-serving>=0.1\npypto-lib>=0.1\n", encoding="utf-8")
            digest, pin = inspect_standalone_package(pkg, "qwen", packaging_profile="flexible")
            self.assertEqual(digest, directory_digest(pkg))
            self.assertEqual(pin, COMMIT_A)

            for bad_req in ("vllm-ascend>=0.1\n", "-e ./other\n", "-r extra.txt\n"):
                (pkg / "requirements.txt").write_text(bad_req, encoding="utf-8")
                with self.assertRaises(ValueError):
                    inspect_standalone_package(pkg, "qwen", packaging_profile="flexible")
            (pkg / "requirements.txt").unlink()

            cache = pkg / "__pycache__/x.pyc"
            cache.parent.mkdir()
            cache.write_bytes(b"x")
            with self.assertRaises(ValueError):
                inspect_standalone_package(pkg, "qwen", packaging_profile="flexible")
            cache.unlink()
            cache.parent.rmdir()

            link_root = root / "link-svc"
            link_root.symlink_to(pkg)
            with self.assertRaises(ValueError):
                inspect_standalone_package(link_root, "qwen", packaging_profile="flexible")

            # verified_artifacts rejects absolute path and symlink artifact
            ev_file = root / "ev.json"
            raw = root / "raw.log"
            raw.write_text("ok", encoding="utf-8")
            with self.assertRaises(ValueError):
                verified_artifacts([{"path": str(raw), "sha256": sha256(raw)}], ev_file)
            sym = root / "sym.log"
            sym.symlink_to(raw)
            with self.assertRaises(ValueError):
                verified_artifacts([{"path": sym.name, "sha256": sha256(raw)}], ev_file)

    def test_target_config_identity_and_pin_conflict(self):
        v1 = resolve_target_config({"schema": 1})
        self.assertEqual((v1["packaging_profile"], v1["check_cli_flags"]), ("strict_12_file", True))

        v2 = resolve_target_config({"schema": 2, "target": {"type": "standalone_artifact"}})
        self.assertEqual((v2["packaging_profile"], v2["check_cli_flags"]), ("flexible", False))

        with self.assertRaises(ValueError):
            resolve_target_config({"schema": 2, "target": {"type": "standalone_artifact", "require_pin": "false"}})
        with self.assertRaises(ValueError):
            resolve_target_config({"schema": 2, "target": {"type": "pypto_serving_integrated"}})
        with self.assertRaises(ValueError):
            check_identity({"spec_sha256": SPEC_HASH, "target_type": "bogus", "package_sha256": PKG_HASH}, SPEC_HASH)
        with self.assertRaises(ValueError):
            inspect_integrated_target(
                {"source_revisions": {"pypto-serving": COMMIT_A}, "model_family": "a"},
                expected_model_family="b",
            )

        with TemporaryDirectory() as tmp:
            pkg = _make_flexible_package(Path(tmp) / "pkg")
            spec = _v2_spec({"type": "standalone_artifact"})
            with self.assertRaisesRegex(ValueError, "conflicts"):
                build_serving_identity(pkg, spec, SPEC_HASH, v2, pypto_revision=COMMIT_B)

            # graduation_compare baseline identity must ignore candidate --pypto-revision
            desc = _write_json(Path(tmp) / "desc.json", {
                "source_revisions": {"pypto-serving": COMMIT_B},
                "model_family": "qwen3",
            })
            grad_cfg = resolve_target_config({"schema": 2, "target": {"type": "graduation_compare", "model_family": "qwen3"}})
            grad_id = build_serving_identity(
                pkg, _v2_spec({"type": "graduation_compare", "model_family": "qwen3"}), SPEC_HASH, grad_cfg,
                pypto_revision=COMMIT_B, target_descriptor_path=desc, baseline_package_path=pkg,
            )
            self.assertEqual(grad_id["baseline"]["pypto_revision"], COMMIT_A)

    def test_preflight_git_acl_renames_untracked_and_explicit_scope(self):
        # Business repo dirs (tests/, scripts/) are allowed unless explicitly listed
        self.assertTrue(check_readonly_diff(["tests/test_a.py", "scripts/run.py"], [])["passed"])
        self.assertFalse(check_readonly_diff(["a/../protected/x.py"], ["protected/**"])["passed"])
        self.assertFalse(check_readonly_diff(["protected/file.py"], ["protected/"])["passed"])
        self.assertFalse(check_readonly_diff(["foo.py"], ["**/foo.py"])["passed"])
        self.assertFalse(check_readonly_diff(["a/foo.py"], ["a/**/foo.py"])["passed"])
        self.assertFalse(check_readonly_diff(["a/b/c/foo.py"], ["a/**/foo.py"])["passed"])
        self.assertFalse(check_readonly_diff(["../outside.py"], [])["passed"])

        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
            (repo / "protected").mkdir()
            (repo / "protected/file.py").write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "protected/file.py"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True)
            subprocess.run(["git", "-C", str(repo), "mv", "protected/file.py", "moved.py"], check=True)
            (repo / "protected/new.py").write_text("untracked\n", encoding="utf-8")

            spec = repo / "spec.yaml"
            spec.write_text(yaml.safe_dump({
                "schema": 2,
                "task": {"scenario": "serving-test"},
                "target": {"type": "standalone_artifact"},
                "deployment": {"served_model_name": "qwen3-8b"},
                "features": {"required": ["http"]},
                "readonly_paths": ["protected/**"],
            }), encoding="utf-8")
            self.assertEqual(check_spec_preflight(spec)["readonly_paths"], ["protected/**"])

            proc = _run_module("validation.preflight", "--spec", str(spec), "--repo", str(repo))
            self.assertEqual(proc.returncode, 2)
            violated = {v["path"] for v in json.loads(proc.stdout)["readonly_acl"]["violations"]}
            self.assertIn("protected/file.py", violated)
            self.assertIn("protected/new.py", violated)

            before = spec.read_text(encoding="utf-8")
            p_clobber = _run_module("validation.preflight", "--spec", str(spec), "--output", str(spec))
            self.assertEqual(p_clobber.returncode, 2)
            self.assertEqual(spec.read_text(encoding="utf-8"), before)

    def test_release_gate_all_targets_anti_cheating_and_p90_graduation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ev = root / "ev"
            ev.mkdir()
            pkg = _make_flexible_package(root / "pkg")
            replay_pkg = _make_flexible_package(root / "replay_pkg")

            # 1. standalone_artifact with check_cli_flags=False (1P1D/Router black-box path)
            spec_s = root / "spec_s.yaml"
            spec_s.write_text(yaml.safe_dump(_v2_spec({"type": "standalone_artifact"})), encoding="utf-8")
            sh_s = sha256(spec_s)
            id_s = {"target_type": "standalone_artifact", "spec_sha256": sh_s,
                    "package_sha256": directory_digest(pkg), "pypto_revision": COMMIT_A}
            serving_s = _write_json(ev / "serving_s.json", _make_serving_report(id_s, replay_pkg, include_cli=False))
            replay_s = _make_replay(ev / "replay_s.json", id_s, replay_pkg)
            perf_s = _make_perf(ev / "perf_s.json", sh_s, id_s)
            acc_s = _write_json(ev / "acc_s.json", _make_accuracy(id_s))
            rep_s = validate_release(spec_s, serving_path=serving_s, performance_path=perf_s,
                                     accuracy_path=acc_s, replay_path=replay_s, package_path=pkg)
            self.assertTrue(rep_s["release_accepted"])
            self.assertTrue(rep_s["isolated_replay_verified"])

            # Tampered replay copy rejected
            tampered = _make_flexible_package(root / "tampered")
            (tampered / "models/a3/model.py").write_text("# tampered\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Isolated replay copy differs"):
                validate_release(
                    spec_s,
                    serving_path=_write_json(ev / "srv_t.json", _make_serving_report(id_s, tampered)),
                    performance_path=perf_s, accuracy_path=acc_s,
                    replay_path=_make_replay(ev / "rpl_t.json", id_s, tampered), package_path=pkg,
                )

            # Duplicate/skipped and failed extra probes rejected
            dup_srv = _make_serving_report(id_s, replay_pkg)
            dup_srv["checks"].insert(0, {"id": "http.health", "status": "skipped"})
            with self.assertRaises(ValueError):
                validate_release(spec_s, serving_path=_write_json(ev / "srv_dup.json", dup_srv),
                                 performance_path=perf_s, accuracy_path=acc_s, replay_path=replay_s, package_path=pkg)
            fail_srv = _make_serving_report(id_s, replay_pkg)
            fail_srv["checks"].append({"id": "extra.probe", "status": "failed"})
            with self.assertRaises(ValueError):
                validate_release(spec_s, serving_path=_write_json(ev / "srv_fail.json", fail_srv),
                                 performance_path=perf_s, accuracy_path=acc_s, replay_path=replay_s, package_path=pkg)

            # Output clobber guard protects package, replay dir, and inputs
            sentinel = pkg / "models/a3/model.py"
            orig = sentinel.read_text(encoding="utf-8")
            proc_guard = _run_module(
                "validation.release_gate", "--spec", str(spec_s), "--serving", str(serving_s),
                "--package", str(pkg), "--replay", str(replay_s), "--output", str(sentinel),
            )
            self.assertEqual(proc_guard.returncode, 2)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), orig)

            # 2. pypto_serving_integrated
            spec_i = root / "spec_i.yaml"
            spec_i.write_text(yaml.safe_dump(_v2_spec({"type": "pypto_serving_integrated", "model_family": "qwen3"})), encoding="utf-8")
            sh_i = sha256(spec_i)
            desc = _write_json(ev / "desc.json", {
                "source_revisions": {"pypto-serving": COMMIT_A, "pypto-lib": COMMIT_B},
                "model_family": "qwen3",
            })
            id_i = {"target_type": "pypto_serving_integrated", "spec_sha256": sh_i,
                    "source_revisions": {"pypto-serving": COMMIT_A, "pypto-lib": COMMIT_B}, "model_family": "qwen3"}
            rep_i = validate_release(
                spec_i,
                serving_path=_write_json(ev / "srv_i.json", _make_serving_report(id_i, root / "int_run")),
                performance_path=_make_perf(ev / "perf_i.json", sh_i, id_i),
                accuracy_path=_write_json(ev / "acc_i.json", _make_accuracy(id_i)),
                target_descriptor_path=desc,
            )
            self.assertTrue(rep_i["release_accepted"])
            self.assertFalse(rep_i["isolated_replay_verified"])

            # 3. graduation_compare using non-p95 (p90) across 2 cases
            spec_g = root / "spec_g.yaml"
            spec_g.write_text(yaml.safe_dump(_v2_spec(
                {"type": "graduation_compare", "model_family": "qwen3", "graduation_thresholds": {"max_slowdown": 1.05}},
                include_long=True,
            )), encoding="utf-8")
            sh_g = sha256(spec_g)
            base_id = {"spec_sha256": sh_g, "package_sha256": directory_digest(pkg), "pypto_revision": COMMIT_A}
            cand_id = {"spec_sha256": sh_g, "source_revisions": {"pypto-serving": COMMIT_A, "pypto-lib": COMMIT_B}, "model_family": "qwen3"}
            id_g = {"target_type": "graduation_compare", "spec_sha256": sh_g, "baseline": base_id, "candidate": cand_id}
            srv_g = _write_json(ev / "srv_g.json", _make_serving_report(id_g, replay_pkg))
            perf_g = _make_perf(ev / "perf_g.json", sh_g, id_g, ttft_p90=10.2, long_ttft_p90=31.0)
            acc_g = _write_json(ev / "acc_g.json", _make_accuracy(id_g, score=94.8))
            grad_ok = _write_json(ev / "grad_ok.json", {
                "identity": base_id,
                "accuracy": _make_accuracy(base_id, score=95.0),
                "performance": _make_perf_run(base_id, engine="pypto", ttft_p90=10.0, long_ttft_p90=30.0),
            })
            rep_g = validate_release(
                spec_g, serving_path=srv_g, performance_path=perf_g, accuracy_path=acc_g,
                package_path=pkg, target_descriptor_path=desc, graduation_baseline_path=grad_ok,
            )
            self.assertTrue(rep_g["graduation"]["passed"])

            # max_slowdown < 1.0 (requiring speedup) is accepted by config and enforced
            spec_g_fast = root / "spec_g_fast.yaml"
            spec_g_fast.write_text(yaml.safe_dump(_v2_spec(
                {"type": "graduation_compare", "model_family": "qwen3", "graduation_thresholds": {"max_slowdown": 0.95}},
                include_long=True,
            )), encoding="utf-8")
            sh_gf = sha256(spec_g_fast)
            base_id_gf = {**base_id, "spec_sha256": sh_gf}
            cand_id_gf = {**cand_id, "spec_sha256": sh_gf}
            id_gf = {"target_type": "graduation_compare", "spec_sha256": sh_gf, "baseline": base_id_gf, "candidate": cand_id_gf}
            with self.assertRaisesRegex(ValueError, "Graduation equivalence check failed"):
                validate_release(
                    spec_g_fast,
                    serving_path=_write_json(ev / "srv_gf.json", _make_serving_report(id_gf, replay_pkg)),
                    performance_path=_make_perf(ev / "perf_gf.json", sh_gf, id_gf, ttft_p90=10.2, long_ttft_p90=31.0),
                    accuracy_path=_write_json(ev / "acc_gf.json", _make_accuracy(id_gf, score=94.8)),
                    package_path=pkg, target_descriptor_path=desc,
                    graduation_baseline_path=_write_json(ev / "grad_gf.json", {
                        "identity": base_id_gf,
                        "accuracy": _make_accuracy(base_id_gf, score=95.0),
                        "performance": _make_perf_run(base_id_gf, engine="pypto", ttft_p90=10.0, long_ttft_p90=30.0),
                    }),
                )

            # 4. schema: 1 compatibility without target_type in evidence identity
            strict_pkg = root / "pypto-serving-qwen3-8b"
            strict_replay = root / "replay_strict" / "pypto-serving-qwen3-8b"
            for target_dir in (strict_pkg, strict_replay):
                (target_dir / "serving").mkdir(parents=True, exist_ok=True)
                for name in ("README.md", "pypto.pin", "requirements.txt", "run.sh",
                             "serving/api.py", "serving/distributed.py", "serving/engine.py",
                             "serving/kv_cache.py", "serving/model.py", "serving/runtime.py",
                             "serving/schedule.py", "serving/weight.py"):
                    (target_dir / name).write_text("", encoding="utf-8")
                (target_dir / "pypto.pin").write_text(COMMIT_A + "\n", encoding="utf-8")
                (target_dir / "run.sh").chmod(0o755)
            spec_v1 = root / "spec_v1.yaml"
            v1_data = {k: v for k, v in _v2_spec({"type": "standalone_artifact"}).items() if k != "target"}
            v1_data["schema"] = 1
            spec_v1.write_text(yaml.safe_dump(v1_data), encoding="utf-8")
            sh_v1 = sha256(spec_v1)
            strict_digest, strict_pin = inspect_standalone_package(strict_pkg, "qwen3-8b", packaging_profile="strict_12_file")
            id_v1 = {"spec_sha256": sh_v1, "package_sha256": strict_digest, "pypto_revision": strict_pin}
            rep_v1 = validate_release(
                spec_v1,
                serving_path=_write_json(ev / "srv_v1.json", _make_serving_report(id_v1, strict_replay, include_cli=True)),
                performance_path=_make_perf(ev / "perf_v1.json", sh_v1, id_v1),
                accuracy_path=_write_json(ev / "acc_v1.json", _make_accuracy(id_v1)),
                replay_path=_make_replay(ev / "rpl_v1.json", id_v1, strict_replay),
                package_path=strict_pkg,
            )
            self.assertTrue(rep_v1["release_accepted"])

            # Slowdown on 2nd case (p90) caught
            grad_fast_long = _write_json(ev / "grad_bad.json", {
                "identity": base_id,
                "accuracy": _make_accuracy(base_id, score=95.0),
                "performance": _make_perf_run(base_id, engine="pypto", ttft_p90=10.0, long_ttft_p90=25.0),
            })
            with self.assertRaisesRegex(ValueError, "Graduation equivalence check failed"):
                validate_release(
                    spec_g, serving_path=srv_g, performance_path=perf_g, accuracy_path=acc_g,
                    package_path=pkg, target_descriptor_path=desc, graduation_baseline_path=grad_fast_long,
                )

            # Unauthenticated baseline, mismatched workload_sha256, and profiling_enabled=True rejected
            for bad_payload in (
                {"accuracy": _make_accuracy(base_id)},
                {"identity": base_id, "accuracy": _make_accuracy(base_id),
                 "performance": _make_perf_run(base_id, engine="pypto", long_ttft_p90=30.0, workload_sha="e" * 64)},
                {"identity": base_id, "accuracy": _make_accuracy(base_id),
                 "performance": _make_perf_run(base_id, engine="pypto", long_ttft_p90=30.0, profiling_enabled=True)},
            ):
                bad_file = _write_json(ev / "grad_invalid.json", bad_payload)
                with self.assertRaises(ValueError):
                    validate_release(
                        spec_g, serving_path=srv_g, performance_path=perf_g, accuracy_path=acc_g,
                        package_path=pkg, target_descriptor_path=desc, graduation_baseline_path=bad_file,
                    )

    def test_release_gate_performance_metrics_summary_and_json_pointer(self):
        def json_pointer(doc: dict, pointer: str):
            assert pointer.startswith("/")
            cur = doc
            for token in pointer.split("/")[1:]:
                cur = cur[token.replace("~1", "/").replace("~0", "~")]
            return cur

        def build_rounds(ttft_p50, ttft_p95, tpot_p50, tpot_p95, tps_values):
            rounds = []
            for idx in range(3):
                row = {
                    "warmup_requests": 5, "successful_requests": 20, "failed_requests": 0,
                    "ttft": {"p50": ttft_p50[idx], "p95": ttft_p95[idx]},
                    "tpot": {"p50": tpot_p50[idx], "p95": tpot_p95[idx]},
                }
                if tps_values[idx] is not None:
                    row["output_tokens_per_s"] = tps_values[idx]
                rounds.append(row)
            return rounds

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ev = root / "ev"
            ev.mkdir()
            pkg = _make_flexible_package(root / "pkg")
            replay_pkg = _make_flexible_package(root / "replay_pkg")
            spec_path = root / "spec.yaml"
            spec_data = {
                "schema": 2,
                "task": {"scenario": "serving-test"},
                "target": {"type": "standalone_artifact"},
                "deployment": {"served_model_name": "qwen3-8b", "max_model_len": 2048, "max_num_seqs": 8},
                "features": {"required": ["http"]},
                "workload": {
                    "repetitions": 3, "requests_per_point": 20, "warmup_requests": 5,
                    "performance_cases": [
                        {"id": "short", "prompt_tokens": 128, "output_tokens": 128, "concurrency": [1, 4]},
                        {"id": "long", "prompt_tokens": 512, "output_tokens": 128, "concurrency": [2]},
                    ],
                },
                "performance": {
                    "baseline": "vllm-ascend", "baseline_version": "0.32",
                    "required_metrics": ["ttft", "tpot"], "latency_statistics": ["p50", "p95"],
                    "max_slowdown": 1.25,
                },
                "accuracy": {"dataset_config": "ceval", "split": "test", "score_threshold_percent": 90.0},
            }
            spec_path.write_text(yaml.safe_dump(spec_data), encoding="utf-8")
            sh = sha256(spec_path)
            ident = {
                "target_type": "standalone_artifact", "spec_sha256": sh,
                "package_sha256": directory_digest(pkg), "pypto_revision": COMMIT_A,
            }
            serving_path = _write_json(ev / "serving.json", _make_serving_report(ident, replay_pkg))
            replay_path = _make_replay(ev / "replay.json", ident, replay_pkg)
            acc_path = _write_json(ev / "acc.json", _make_accuracy(ident, score=93.5))

            wl_sha = "f" * 64
            base = {
                "identity": {"spec_sha256": sh}, "engine": "vllm-ascend", "engine_version": "0.32",
                "workload_sha256": wl_sha, "profiling_enabled": False,
                "cases": [
                    {"id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": build_rounds([20, 20, 20], [40, 40, 40], [4, 4, 4], [8, 8, 8], [100, 100, 100])},
                    {"id": "short", "concurrency": 4, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": build_rounds([30, 30, 30], [50, 50, 50], [5, 5, 5], [10, 10, 10], [200, 200, 200])},
                    {"id": "long", "concurrency": 2, "prompt_tokens": 512, "output_tokens": 128,
                     "rounds": build_rounds([60, 60, 60], [100, 100, 100], [6, 6, 6], [12, 12, 12], [80, 80, 80])},
                ],
            }
            # Deliberately unsorted candidate cases to assert deterministic sorted output keys
            cand_full = {
                "identity": ident, "engine": "pypto", "engine_version": "0.32",
                "workload_sha256": wl_sha, "profiling_enabled": False,
                "cases": [
                    {"id": "short", "concurrency": 4, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": build_rounds([34, 30, 32], [58, 52, 55], [6, 5, 5.5], [11, 10, 10.5], [260, 220, 240])},
                    {"id": "long", "concurrency": 2, "prompt_tokens": 512, "output_tokens": 128,
                     "rounds": build_rounds([72, 66, 69], [118, 110, 114], [7.2, 6.0, 6.6], [13.2, 12.0, 12.6], [95, 85, 90])},
                    {"id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": build_rounds([24, 18, 22], [46, 40, 44], [4.2, 3.8, 4.0], [8.8, 8.0, 8.4], [130, 110, 120])},
                ],
            }
            rep = validate_release(
                spec_path, serving_path=serving_path,
                performance_path=_write_json(ev / "perf_full.json", {"baseline": base, "candidate": cand_full}),
                accuracy_path=acc_path, replay_path=replay_path, package_path=pkg,
            )
            metrics = rep["metrics"]
            self.assertAlmostEqual(metrics["worst_ttft_ratio"], 69 / 60)
            self.assertAlmostEqual(metrics["worst_tpot_ratio"], 6.6 / 6.0)
            self.assertEqual(metrics["accuracy_score_percent"], 93.5)

            perf_summary = metrics["performance"]
            self.assertEqual(list(perf_summary.keys()), ["long", "short"])
            self.assertEqual(list(perf_summary["short"].keys()), ["c1", "c4"])
            self.assertEqual(list(perf_summary["long"].keys()), ["c2"])
            for cid, conc_map in perf_summary.items():
                self.assertNotIn("/", cid)
                for ckey, m_map in conc_map.items():
                    self.assertNotIn("/", ckey)
                    for mkey in m_map:
                        self.assertNotIn("/", mkey)

            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c1/ttft_p50_ms"), 22)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c1/ttft_p95_ms"), 44)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c1/tpot_p50_ms"), 4.0)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c1/tpot_p95_ms"), 8.4)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c1/output_tokens_per_s"), 120)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c4/tpot_p50_ms"), 5.5)
            self.assertEqual(json_pointer(rep, "/metrics/performance/short/c4/output_tokens_per_s"), 240)
            self.assertEqual(json_pointer(rep, "/metrics/performance/long/c2/ttft_p95_ms"), 114)
            self.assertEqual(json_pointer(rep, "/metrics/performance/long/c2/output_tokens_per_s"), 90)

            # Omitted key or partial None omits output_tokens_per_s when SLO doesn't require it
            short_c4_rounds = build_rounds([34, 30, 32], [58, 52, 55], [6, 5, 5.5], [11, 10, 10.5], [260, 220, 240])
            short_c4_rounds[1]["output_tokens_per_s"] = None
            cand_partial = {
                "identity": ident, "engine": "pypto", "engine_version": "0.32",
                "workload_sha256": wl_sha, "profiling_enabled": False,
                "cases": [
                    {"id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": build_rounds([24, 18, 22], [46, 40, 44], [4.2, 3.8, 4.0], [8.8, 8.0, 8.4], [None, None, None])},
                    {"id": "short", "concurrency": 4, "prompt_tokens": 128, "output_tokens": 128,
                     "rounds": short_c4_rounds},
                    {"id": "long", "concurrency": 2, "prompt_tokens": 512, "output_tokens": 128,
                     "rounds": build_rounds([72, 66, 69], [118, 110, 114], [7.2, 6.0, 6.6], [13.2, 12.0, 12.6], [95, 85, 90])},
                ],
            }
            rep_partial = validate_release(
                spec_path, serving_path=serving_path,
                performance_path=_write_json(ev / "perf_partial.json", {"baseline": base, "candidate": cand_partial}),
                accuracy_path=acc_path, replay_path=replay_path, package_path=pkg,
            )
            self.assertNotIn("output_tokens_per_s", rep_partial["metrics"]["performance"]["short"]["c1"])
            self.assertNotIn("output_tokens_per_s", rep_partial["metrics"]["performance"]["short"]["c4"])
            self.assertEqual(rep_partial["metrics"]["performance"]["short"]["c1"]["ttft_p95_ms"], 44)
            self.assertEqual(rep_partial["metrics"]["performance"]["long"]["c2"]["output_tokens_per_s"], 90)

            # Malformed non-None output_tokens_per_s values must fail loudly
            for bad_tps in (True, 0, -1, "100", float("nan")):
                cand_bad = json.loads(json.dumps(cand_full))
                cand_bad["cases"][2]["rounds"][0]["output_tokens_per_s"] = bad_tps
                with self.assertRaisesRegex(ValueError, "output_tokens_per_s"):
                    validate_release(
                        spec_path, serving_path=serving_path,
                        performance_path=_write_json(ev / "perf_bad_tps.json", {"baseline": base, "candidate": cand_bad}),
                        accuracy_path=acc_path, replay_path=replay_path, package_path=pkg,
                    )

    def test_negative_boundaries_record_query_and_guard(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "neg.jsonl"
            append_negative_boundary(ledger, {
                "context": "a3-qwen3-tp1", "hypothesis": "fuse moe",
                "failure_class": "precision", "root_cause_signature": "fp16-overflow",
                "reversible_condition": "cann >= 9.1",
            })
            append_negative_boundary(ledger, {
                "context": "a3-ds4-tp4", "hypothesis": "async step",
                "failure_class": "oom", "root_cause_signature": "heap-full",
                "reversible_condition": "larger heap",
            })
            res = query_negative_boundaries(ledger, "a3-qwen3-tp1")
            self.assertEqual(len(res["matching"]), 1)
            self.assertEqual(len(res["other_context"]), 1)

            inp = _write_json(root / "entry.json", {
                "context": "a3-qwen3-tp1", "hypothesis": "x", "failure_class": "y",
                "root_cause_signature": "z", "reversible_condition": "never",
            })
            p = _run_module("validation.negative_boundaries", "record", "--input", str(inp), "--ledger", str(inp))
            self.assertEqual(p.returncode, 2)

    def test_release_gate_json_metrics_and_behavior_cases(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ev = root / "ev"
            ev.mkdir()
            pkg = _make_flexible_package(root / "pkg")
            replay_pkg = _make_flexible_package(root / "replay_pkg")

            spec_data = _v2_spec({"type": "standalone_artifact"})
            spec_data["features"]["required"] = ["http", "ttft-tpot-observability", "chat-output-budget"]
            spec_path = root / "spec.yaml"
            spec_path.write_text(yaml.safe_dump(spec_data), encoding="utf-8")
            sh = sha256(spec_path)
            ident = {
                "target_type": "standalone_artifact",
                "spec_sha256": sh,
                "package_sha256": directory_digest(pkg),
                "pypto_revision": COMMIT_A,
            }
            artifact = ev / "budget.json"
            artifact.write_text("{}\n", encoding="utf-8")
            behavior_ok = _write_json(ev / "behavior_ok.json", {
                "identity": ident,
                "features": {
                    "chat-output-budget": {
                        "status": "passed",
                        "case_id": "budget-context",
                        "cases": {"chat_output_budget_context": "passed"},
                        "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}],
                    },
                },
            })
            behavior_missing = _write_json(ev / "behavior_missing.json", {
                "identity": ident,
                "features": {
                    "chat-output-budget": {
                        "status": "passed",
                        "case_id": "budget-context",
                        "cases": {},
                        "artifacts": [{"path": artifact.name, "sha256": sha256(artifact)}],
                    },
                },
            })
            probe_ids = [
                "manifest.command", "manifest.features", "runtime.start", "runtime.shutdown",
                "http.health", "http.models", "http.chat_completion",
                "metrics.endpoint", "metrics.json.fields", "metrics.json.deltas",
            ]
            serving_ok = _write_json(ev / "serving_ok.json", {
                "schema": 1,
                "status": "passed",
                "metadata": {
                    "scope": "runtime",
                    "metrics_format": "json",
                    "required_features": spec_data["features"]["required"],
                    "service_root": str(replay_pkg),
                    "identity": ident,
                    "behavior_evidence": {"path": behavior_ok.name, "sha256": sha256(behavior_ok)},
                },
                "checks": [{"id": cid, "status": "passed"} for cid in probe_ids],
            })
            replay_path = _make_replay(ev / "replay.json", ident, replay_pkg)
            perf_path = _make_perf(ev / "perf.json", sh, ident)
            acc_path = _write_json(ev / "acc.json", _make_accuracy(ident))

            rep = validate_release(
                spec_path,
                serving_path=serving_ok,
                performance_path=perf_path,
                accuracy_path=acc_path,
                replay_path=replay_path,
                package_path=pkg,
            )
            self.assertTrue(rep["release_accepted"])

            serving_missing = _write_json(ev / "serving_missing.json", {
                "schema": 1,
                "status": "passed",
                "metadata": {
                    "scope": "runtime",
                    "metrics_format": "json",
                    "required_features": spec_data["features"]["required"],
                    "service_root": str(replay_pkg),
                    "identity": ident,
                    "behavior_evidence": {"path": behavior_missing.name, "sha256": sha256(behavior_missing)},
                },
                "checks": [{"id": cid, "status": "passed"} for cid in probe_ids],
            })
            with self.assertRaisesRegex(ValueError, "Missing passing evidence for required serving behavior"):
                validate_release(
                    spec_path,
                    serving_path=serving_missing,
                    performance_path=perf_path,
                    accuracy_path=acc_path,
                    replay_path=replay_path,
                    package_path=pkg,
                )

            # Behavior artifact inside production package must be rejected even when outside replay_root
            pkg_artifact = pkg / "models/a3/model.py"
            rel_to_ev = os.path.relpath(pkg_artifact, ev)
            behavior_in_pkg = _write_json(ev / "behavior_in_pkg.json", {
                "identity": ident,
                "features": {
                    "chat-output-budget": {
                        "status": "passed",
                        "case_id": "budget-context",
                        "cases": {"chat_output_budget_context": "passed"},
                        "artifacts": [{"path": rel_to_ev, "sha256": sha256(pkg_artifact)}],
                    },
                },
            })
            serving_in_pkg = _write_json(ev / "serving_in_pkg.json", {
                "schema": 1,
                "status": "passed",
                "metadata": {
                    "scope": "runtime",
                    "metrics_format": "json",
                    "required_features": spec_data["features"]["required"],
                    "service_root": str(replay_pkg),
                    "identity": ident,
                    "behavior_evidence": {"path": behavior_in_pkg.name, "sha256": sha256(behavior_in_pkg)},
                },
                "checks": [{"id": cid, "status": "passed"} for cid in probe_ids],
            })
            with self.assertRaisesRegex(ValueError, "outside"):
                validate_release(
                    spec_path,
                    serving_path=serving_in_pkg,
                    performance_path=perf_path,
                    accuracy_path=acc_path,
                    replay_path=replay_path,
                    package_path=pkg,
                )

            # guard_output_path must still protect serving.metadata.service_root when --replay is passed
            bad_replay = ev / "bad_replay.json"
            bad_replay.write_text("{not-json", encoding="utf-8")
            clobber_target = replay_pkg / "models/a3/model.py"
            p_guard = _run_module(
                "validation.release_gate",
                "--spec", str(spec_path),
                "--serving", str(serving_ok),
                "--replay", str(bad_replay),
                "--output", str(clobber_target),
            )
            self.assertEqual(p_guard.returncode, 2)
            self.assertEqual(clobber_target.read_text(encoding="utf-8"), "# model\n")

            # run_serving_validation must fail closed on unsupported spec schema
            bad_spec = root / "bad_spec.yaml"
            bad_spec.write_text(yaml.safe_dump({**spec_data, "schema": 3}), encoding="utf-8")
            manifest_path = root / "manifest.yaml"
            manifest_path.write_text(yaml.safe_dump({
                "schema": 1,
                "service": {"command": ["./run.sh"]},
                "features": {"supported": spec_data["features"]["required"]},
            }), encoding="utf-8")
            out_bad = ev / "srv_bad_schema.json"
            p_srv = _run_module(
                "validation.serving.run_serving_validation",
                "--spec", str(bad_spec),
                "--service-root", str(pkg),
                "--manifest", str(manifest_path),
                "--output", str(out_bad),
                "--static-only",
            )
            self.assertEqual(p_srv.returncode, 1)
            self.assertIn("schema", json.loads(out_bad.read_text(encoding="utf-8"))["checks"][0]["error"])


if __name__ == "__main__":
    unittest.main()
