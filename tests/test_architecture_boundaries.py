"""AST and layout tests enforcing Clean Architecture boundaries and One-File One-Responsibility rules."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
CONFIGS = ROOT / "configs"
SCRIPTS = ROOT / "scripts"

FORBIDDEN_DOMAIN_IMPORTS = {
    "requests",
    "pypdf",
    "fastapi",
    "rich",
    "uvicorn",
    "infrastructure",
    "application",
    "configs",
    "urllib",
    "http",
    "socket",
    "kafka",
    "minio",
    "pyarrow",
    "boto3",
}

FORBIDDEN_APPLICATION_IMPORTS = {
    "requests",
    "pypdf",
    "fastapi",
    "rich",
    "uvicorn",
    "infrastructure",
    "configs",
    "kafka",
    "minio",
    "pyarrow",
    "boto3",
}

FORBIDDEN_LEGACY_TERMS = (
    "stackexchange",
    "mastodon",
    "praw",
    "reextract",
    "preview_html",
)

GENERIC_DISALLOWED_NAMES = {
    "utils.py",
    "text_utils.py",
    "helpers.py",
    "_helpers.py",
    "base.py",
    "base_config.py",
    "container.py",
    "models.py",
    "ports.py",
    "common.py",
    "misc.py",
}


def _collect_imported_modules(py_file: Path) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module)
    return roots


class ArchitectureBoundaryTests(unittest.TestCase):
    def test_domain_has_zero_io_or_outer_layer_imports(self) -> None:
        domain_files = sorted((SRC / "domain").rglob("*.py"))
        self.assertTrue(domain_files, "No domain files found")
        for py_file in domain_files:
            imported = _collect_imported_modules(py_file)
            for imp in imported:
                root_module = imp.split(".")[0]
                if root_module == "src":
                    parts = imp.split(".")
                    if len(parts) > 1 and parts[1] in ("infrastructure", "application"):
                        self.fail(f"{py_file.name} imports outer layer: {imp}")
                else:
                    bad = root_module in FORBIDDEN_DOMAIN_IMPORTS
                    self.assertFalse(bad, f"{py_file.name} imports forbidden module: {root_module}")

            src = py_file.read_text(encoding="utf-8")
            for forbidden_call in (".write_text(", ".write_bytes(", ".read_text(", ".mkdir("):
                self.assertNotIn(forbidden_call, src, f"{py_file.name} performs file I/O: {forbidden_call}")

    def test_application_depends_only_on_domain_shared_and_stdlib(self) -> None:
        app_files = sorted((SRC / "application").rglob("*.py"))
        self.assertTrue(app_files, "No application files found")
        for py_file in app_files:
            imported = _collect_imported_modules(py_file)
            for imp in imported:
                root_module = imp.split(".")[0]
                if root_module == "src":
                    parts = imp.split(".")
                    if len(parts) > 1 and parts[1] in ("infrastructure",):
                        self.fail(f"{py_file.name} imports forbidden infrastructure layer: {imp}")
                else:
                    bad = root_module in FORBIDDEN_APPLICATION_IMPORTS
                    self.assertFalse(bad, f"{py_file.name} imports forbidden module: {root_module}")

    def test_src_never_imports_from_configs(self) -> None:
        for py_file in sorted(SRC.rglob("*.py")):
            imported = _collect_imported_modules(py_file)
            for imp in imported:
                self.assertFalse(
                    imp == "configs" or imp.startswith("configs."),
                    f"{py_file.name} imports configs: {imp}",
                )

    def test_one_file_one_responsibility_naming_invariant(self) -> None:
        for directory in (SRC, CONFIGS, SCRIPTS):
            for py_file in sorted(directory.rglob("*.py")):
                self.assertNotIn(
                    py_file.name,
                    GENERIC_DISALLOWED_NAMES,
                    f"Generic file name forbidden under one-file one-responsibility: {py_file}",
                )

    def test_no_runner_python_files_in_repo_root(self) -> None:
        root_py = [p.name for p in sorted(ROOT.glob("*.py"))]
        self.assertEqual(root_py, [], f"Unexpected root .py files found: {root_py}")

    def test_no_excluded_legacy_sources_in_codebase(self) -> None:
        for base_dir in (SRC, CONFIGS, SCRIPTS):
            for py_file in sorted(base_dir.rglob("*.py")):
                lower = py_file.read_text(encoding="utf-8").lower()
                for term in FORBIDDEN_LEGACY_TERMS:
                    self.assertNotIn(
                        term,
                        lower,
                        f"Legacy term {term!r} found in {py_file}",
                    )


if __name__ == "__main__":
    unittest.main()
