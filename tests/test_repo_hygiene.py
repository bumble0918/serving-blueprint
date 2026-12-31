import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALID_DESCRIPTOR_KINDS = {"skills", "harness", "library", "tool"}
VALID_DESCRIPTOR_KEYS = {"schema", "kind", "name", "description", "install"}
IGNORED_DIR_PARTS = {".git", "__pycache__", ".pytest_cache"}
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
INLINE_CODE_PATTERN = re.compile(r"`[^`]*`")
FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})")


def _iter_repo_files(suffix: str):
    for path in sorted(ROOT.rglob(f"*{suffix}")):
        if any(part in IGNORED_DIR_PARTS for part in path.relative_to(ROOT).parts):
            continue
        if path.is_file():
            yield path


def _strip_code_and_fences(text: str):
    """Yield (line_no, cleaned_line) outside fenced code blocks and inline code."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line_no, line in enumerate(text.splitlines(), start=1):
        match = FENCE_PATTERN.match(line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            continue
        if in_fence:
            continue
        yield line_no, INLINE_CODE_PATTERN.sub("", line)


def _normalize_link_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    else:
        target = target.split(None, 1)[0] if target else ""
    return target.split("#", 1)[0].split("?", 1)[0]


class RepoHygieneTests(unittest.TestCase):
    def test_no_duplicate_python_scripts(self):
        canonical_names = {
            path.name
            for path in (ROOT / "scripts").glob("*.py")
            if path.is_file() and path.name != "__init__.py"
        }
        duplicates = []
        for path in _iter_repo_files(".py"):
            if path.parent == ROOT / "scripts":
                continue
            if path.name in canonical_names:
                duplicates.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(
            duplicates,
            [],
            f"Duplicate copies of scripts/ files found: {duplicates}",
        )

    def test_all_markdown_relative_links_exist(self):
        broken = []
        for md_path in _iter_repo_files(".md"):
            text = md_path.read_text(encoding="utf-8")
            for line_no, cleaned_line in _strip_code_and_fences(text):
                for match in LINK_PATTERN.finditer(cleaned_line):
                    raw_target = match.group(1).strip()
                    if not raw_target or raw_target.startswith(
                        ("#", "http://", "https://", "mailto:", "file://", "data:")
                    ):
                        continue
                    rel_target = _normalize_link_target(raw_target)
                    if not rel_target:
                        continue
                    resolved = (md_path.parent / rel_target).resolve()
                    if not resolved.is_relative_to(ROOT) or not resolved.exists():
                        broken.append(
                            f"{md_path.relative_to(ROOT).as_posix()}:{line_no} -> {raw_target}"
                        )
        self.assertEqual(
            broken,
            [],
            "Broken relative Markdown links:\n" + "\n".join(broken),
        )

    def test_playground_module_descriptor_valid(self):
        descriptor_path = ROOT / "playground-module.json"
        self.assertTrue(descriptor_path.is_file(), "Missing root playground-module.json")
        data = json.loads(descriptor_path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        self.assertEqual(set(data) - VALID_DESCRIPTOR_KEYS, set())
        self.assertIs(type(data.get("schema")), int)
        self.assertEqual(data.get("schema"), 1)
        self.assertIn(data.get("kind"), VALID_DESCRIPTOR_KINDS)
        for optional_key in ("name", "description"):
            if optional_key in data:
                self.assertIsInstance(data[optional_key], str)
                self.assertTrue(data[optional_key].strip())


if __name__ == "__main__":
    unittest.main()
