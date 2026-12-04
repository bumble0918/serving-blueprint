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


def load_spec(path):
    import yaml

    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("spec must be a mapping with schema: 1")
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


def check_identity(value, spec_hash, *, require_package=True):
    if not isinstance(value, dict) or value.get("spec_sha256") != spec_hash:
        raise ValueError("evidence spec_sha256 differs from the task input")
    if require_package and not re.fullmatch("[0-9a-f]{64}", str(value.get("package_sha256", ""))):
        raise ValueError("evidence has no valid package_sha256")
    return value


def verified_artifacts(artifacts, evidence_file, *, outside=None):
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("evidence requires at least one raw artifact")
    paths = []
    for artifact in artifacts:
        path = (evidence_file.parent / nonempty(artifact["path"], "artifact.path")).resolve()
        if outside is not None and path.is_relative_to(outside):
            raise ValueError(f"Artifact must be outside the package: {path}")
        if sha256(path) != artifact.get("sha256"):
            raise ValueError(f"Artifact digest mismatch: {path}")
        paths.append(path)
    return paths
