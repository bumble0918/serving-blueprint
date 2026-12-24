"""Identity and evidence checks shared by the acceptance commands."""

import hashlib
import json
import math
import re
from pathlib import Path

PRODUCTION_FILES = {
    "README.md", "pypto.pin", "requirements.txt", "run.sh",
    *(f"serving/{name}.py" for name in (
        "api", "distributed", "engine", "kv_cache", "model", "runtime", "schedule", "weight",
    )),
}

FORBIDDEN_ARTIFACT_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "build_output"}
FORBIDDEN_ARTIFACT_SUFFIXES = (".pyc", ".pyo")
VALID_TARGET_TYPES = {"standalone_artifact", "pypto_serving_integrated", "graduation_compare"}
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
        return digest.hexdigest()


def read_json(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def load_spec(path, *, allowed_schemas=(1, 2)):
    import yaml

    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if (
        not isinstance(data, dict)
        or type(data.get("schema")) is not int
        or data["schema"] not in allowed_schemas
    ):
        allowed = ", ".join(str(item) for item in allowed_schemas)
        raise ValueError(f"spec must be a mapping with schema in {{{allowed}}}")
    return data


def number(value, label, *, minimum=0, maximum=math.inf, positive=False):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or not minimum <= value <= maximum or (positive and value <= 0)):
        raise ValueError(f"{label}: invalid numeric value {value!r}")
    return value


def integer(value, label, *, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label}: expected an integer >= {minimum}")
    return value


def strict_bool(value, label):
    if type(value) is not bool:
        raise ValueError(f"{label}: expected a boolean, got {value!r}")
    return value


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected a nonempty string")
    return value


def package_digest(root):
    entries = []
    for name in sorted(PRODUCTION_FILES):
        path = root / name
        if not path.is_file() or path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Missing production file or symbolic link: {name}")
        entries.append([name, sha256(path)])
    return hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()


def directory_digest(root):
    """Compute a deterministic SHA-256 over regular files under root."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"Expected a non-symlink directory: {root}")
    entries = []
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()):
        rel = path.relative_to(root)
        rel_posix = rel.as_posix()
        if path.is_symlink():
            raise ValueError(f"Symbolic links are not allowed in artifact: {rel_posix}")
        if any(part in FORBIDDEN_ARTIFACT_DIRS for part in rel.parts) or rel_posix.endswith(FORBIDDEN_ARTIFACT_SUFFIXES):
            raise ValueError(f"Forbidden cache or VCS entry in artifact: {rel_posix}")
        if path.is_file():
            entries.append([rel_posix, sha256(path)])
    if not entries:
        raise ValueError(f"Artifact directory contains no regular files: {root}")
    return hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()


def _validate_standalone_identity(value, spec_hash):
    if not HEX64_RE.fullmatch(str(value.get("package_sha256", ""))):
        raise ValueError("evidence has no valid package_sha256")
    if "pypto_revision" in value and not HEX40_RE.fullmatch(str(value.get("pypto_revision", ""))):
        raise ValueError("evidence has invalid pypto_revision")


def _validate_integrated_identity(value, spec_hash):
    revs = value.get("source_revisions")
    if not isinstance(revs, dict) or not revs:
        raise ValueError("evidence requires a nonempty source_revisions mapping")
    for name, commit in revs.items():
        nonempty(name, "identity.source_revisions key")
        if not HEX40_RE.fullmatch(str(commit)):
            raise ValueError(f"evidence has invalid source_revisions[{name!r}]")
    nonempty(value.get("model_family"), "identity.model_family")


def _validate_graduation_identity(value, spec_hash):
    baseline = value.get("baseline")
    candidate = value.get("candidate")
    if not isinstance(baseline, dict) or not isinstance(candidate, dict):
        raise ValueError("graduation_compare identity requires baseline and candidate objects")
    check_artifact_identity(baseline, spec_hash, target_type="standalone_artifact")
    check_artifact_identity(candidate, spec_hash, target_type="pypto_serving_integrated")


_IDENTITY_VALIDATORS = {
    "standalone_artifact": _validate_standalone_identity,
    "pypto_serving_integrated": _validate_integrated_identity,
    "graduation_compare": _validate_graduation_identity,
}


def check_artifact_identity(value, spec_hash, *, target_type="standalone_artifact", require_artifact=True):
    """Validate identity fields for standalone, integrated, or graduation targets."""
    if not isinstance(value, dict) or value.get("spec_sha256") != spec_hash:
        raise ValueError("evidence spec_sha256 differs from the task input")
    validator = _IDENTITY_VALIDATORS.get(target_type)
    if validator is None:
        raise ValueError(f"Unsupported target_type: {target_type!r}")
    if "target_type" in value and value["target_type"] is not None and value["target_type"] != target_type:
        raise ValueError(
            f"evidence target_type {value['target_type']!r} differs from expected {target_type!r}"
        )
    if require_artifact:
        validator(value, spec_hash)
    return value


def check_identity(value, spec_hash, *, require_package=True):
    if not isinstance(value, dict) or value.get("spec_sha256") != spec_hash:
        raise ValueError("evidence spec_sha256 differs from the task input")
    if "target_type" in value and value["target_type"] is not None:
        return check_artifact_identity(
            value,
            spec_hash,
            target_type=value["target_type"],
            require_artifact=require_package,
        )
    if require_package and not HEX64_RE.fullmatch(str(value.get("package_sha256", ""))):
        raise ValueError("evidence has no valid package_sha256")
    if "pypto_revision" in value and not HEX40_RE.fullmatch(str(value.get("pypto_revision", ""))):
        raise ValueError("evidence has invalid pypto_revision")
    return value


def verified_artifacts(artifacts, evidence_file, *, outside=None):
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("evidence requires at least one raw artifact")
    if outside is None:
        forbidden = ()
    elif isinstance(outside, (str, Path)):
        forbidden = (Path(outside).resolve(),)
    else:
        forbidden = tuple(Path(item).resolve() for item in outside if item is not None)
    paths = []
    for artifact in artifacts:
        raw_path = nonempty(artifact["path"], "artifact.path")
        if Path(raw_path).is_absolute():
            raise ValueError(f"Artifact path must be relative to the evidence file: {raw_path}")
        candidate = evidence_file.parent / raw_path
        if candidate.is_symlink():
            raise ValueError(f"Symbolic links are not allowed as artifacts: {candidate}")
        path = candidate.resolve()
        if not path.is_file():
            raise ValueError(f"Artifact file does not exist: {path}")
        for forbidden_dir in forbidden:
            if path.is_relative_to(forbidden_dir):
                raise ValueError(f"Artifact must be outside {forbidden_dir}: {path}")
        if sha256(path) != artifact.get("sha256"):
            raise ValueError(f"Artifact digest mismatch: {path}")
        paths.append(path)
    return paths
