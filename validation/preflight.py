"""No-device preflight checks: spec structure and explicit read-only Git diff ACL."""

from __future__ import annotations

import argparse
import fnmatch
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from typing import Any

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evidence import integer, load_spec, nonempty, sha256
from validation.targets import resolve_target_config


def _normalize_repo_path(rel_path: str) -> str:
    norm = posixpath.normpath(rel_path.replace("\\", "/"))
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Compile a repo-relative glob pattern supporting ** path segments."""
    out = ["^"]
    idx = 0
    length = len(pattern)
    while idx < length:
        if pattern.startswith("**/", idx):
            out.append("(?:.*/)?")
            idx += 3
        elif pattern.startswith("**", idx):
            out.append(".*")
            idx += 2
        elif pattern[idx] == "*":
            out.append("[^/]*")
            idx += 1
        elif pattern[idx] == "?":
            out.append("[^/]")
            idx += 1
        else:
            out.append(re.escape(pattern[idx]))
            idx += 1
    out.append("$")
    return re.compile("".join(out))


def _matches_pattern(norm_path: str, pattern: str) -> bool:
    raw = pattern.replace("\\", "/")
    is_dir_prefix = raw.endswith("/")
    norm_pat = _normalize_repo_path(raw)
    if is_dir_prefix or norm_pat.endswith("/**"):
        prefix = norm_pat[:-3].rstrip("/") if norm_pat.endswith("/**") else norm_pat.rstrip("/")
        return norm_path == prefix or norm_path.startswith(prefix + "/")
    if "**" in norm_pat:
        return _glob_to_regex(norm_pat).fullmatch(norm_path) is not None
    return fnmatch.fnmatch(norm_path, norm_pat)


def check_readonly_diff(
    changed_files: list[str],
    readonly_patterns: tuple[str, ...] | list[str],
) -> dict[str, Any]:
    """Reject modified paths matching explicit read-only patterns or escaping repo root."""
    violations = []
    for rel in changed_files:
        norm = _normalize_repo_path(rel)
        if norm == ".." or norm.startswith("../") or norm.startswith("/"):
            violations.append({"path": rel, "pattern": "<path-outside-repo>"})
            continue
        for pattern in readonly_patterns:
            if _matches_pattern(norm, pattern):
                violations.append({"path": rel, "pattern": pattern})
                break
    return {"passed": not violations, "violations": violations}


def check_spec_preflight(spec_path: Path) -> dict[str, Any]:
    """Validate schema-1/schema-2 spec basics and resolve target configuration."""
    spec_path = Path(spec_path)
    spec = load_spec(spec_path)
    if not isinstance(spec.get("task"), dict):
        raise ValueError("spec.task must be a mapping")
    scenario = nonempty(spec["task"].get("scenario"), "task.scenario")
    target = resolve_target_config(spec)
    deployment = spec.get("deployment")
    if not isinstance(deployment, dict):
        raise ValueError("spec.deployment must be a mapping")
    nonempty(deployment.get("served_model_name"), "deployment.served_model_name")
    for key in ("max_model_len", "max_num_seqs"):
        if key in deployment:
            integer(deployment[key], f"deployment.{key}", minimum=1)

    features = spec.get("features")
    if not isinstance(features, dict) or not isinstance(features.get("required"), list):
        raise ValueError("spec.features.required must be a list")
    for item in features["required"]:
        nonempty(item, "features.required[]")

    readonly_raw = spec.get("readonly_paths")
    if readonly_raw is None:
        readonly_extra: list[str] = []
    elif isinstance(readonly_raw, list) and all(isinstance(p, str) and p.strip() for p in readonly_raw):
        readonly_extra = list(readonly_raw)
    else:
        raise ValueError("spec.readonly_paths must be a list of nonempty strings")

    return {
        "spec_sha256": sha256(spec_path),
        "schema": spec["schema"],
        "scenario": scenario,
        "target": target,
        "readonly_paths": readonly_extra,
    }


def _git_changed_files(repo: Path, base_ref: str) -> list[str]:
    if not base_ref or base_ref.startswith("-"):
        raise ValueError(f"Invalid git base_ref: {base_ref!r}")
    diff_out = subprocess.check_output(
        ["git", "-C", str(repo), "diff", "--no-renames", "--name-only", "-z", base_ref, "--"],
    )
    untracked_out = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files", "--others", "--exclude-standard", "-z"],
    )
    seen: set[str] = set()
    files: list[str] = []
    for raw in (*diff_out.split(b"\x00"), *untracked_out.split(b"\x00")):
        if not raw:
            continue
        decoded = raw.decode("utf-8", errors="surrogateescape")
        if decoded not in seen:
            seen.add(decoded)
            files.append(decoded)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--changed-file", action="append", default=[])
    parser.add_argument("--readonly-pattern", action="append", default=[])
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--base-ref", default="HEAD")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.output and args.output.resolve() == args.spec.resolve():
        print("preflight failed: --output duplicates --spec", file=sys.stderr)
        return 2

    try:
        spec_info = check_spec_preflight(args.spec)
        changed = list(args.changed_file)
        if args.repo:
            changed.extend(_git_changed_files(args.repo, args.base_ref))
        patterns = list(spec_info["readonly_paths"]) + list(args.readonly_pattern)
        acl = check_readonly_diff(changed, patterns)
        report: dict[str, Any] = {
            "status": "passed" if acl["passed"] else "failed",
            "spec": spec_info,
            "readonly_patterns": patterns,
            "readonly_acl": acl,
        }
    except (ImportError, OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        report = {"status": "failed", "error": str(exc)}

    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    sys.exit(main())
