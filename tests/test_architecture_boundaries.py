"""AST and layout tests enforcing Clean Architecture boundaries and scope rules."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_DOMAIN_IMPORTS = {
    "requests",
    "pypdf",
    "fastapi",
    "rich",
    "uvicorn",
    "infrastructure",
    "application",
    "urllib",
    "http",
    "socket",
}

FORBIDDEN_APPLICATION_IMPORTS = {
    "requests",
    "pypdf",
    "fastapi",
    "rich",
    "uvicorn",
    "infrastructure",
}

FORBIDDEN_LEGACY_TERMS = (
    "stackexchange",
    "mastodon",
    "praw",
    "reextract",
    "preview_html",
)


def _collect_imported_roots(py_file: Path) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


class ArchitectureBoundaryTests(unittest.TestCase):
    def test_domain_has_zero_io_or_outer_layer_imports(self) -> None:
        domain_files = sorted((ROOT / "domain").glob("*.py"))
        self.assertTrue(domain_files)
        for py_file in domain_files:
            imported = _collect_imported_roots(py_file)
            bad = imported & FORBIDDEN_DOMAIN_IMPORTS
            self.assertFalse(bad, f"{py_file.name} imports forbidden modules: {sorted(bad)}")

            src = py_file.read_text(encoding="utf-8")
            for forbidden_call in (".write_text(", ".write_bytes(", ".read_text(", ".mkdir("):
                self.assertNotIn(forbidden_call, src, f"{py_file.name} performs file I/O: {forbidden_call}")

    def test_application_depends_only_on_domain_shared_and_stdlib(self) -> None:
        app_files = sorted((ROOT / "application").glob("*.py"))
        self.assertTrue(app_files)
        for py_file in app_files:
            imported = _collect_imported_roots(py_file)
            bad = imported & FORBIDDEN_APPLICATION_IMPORTS
            self.assertFalse(bad, f"{py_file.name} imports forbidden modules: {sorted(bad)}")

    def test_no_runner_python_files_in_repo_root(self) -> None:
        root_py = [p.name for p in sorted(ROOT.glob("*.py"))]
        self.assertEqual(root_py, [], f"Unexpected root .py files found: {root_py}")

    def test_no_excluded_legacy_sources_in_codebase(self) -> None:
        for layer in ("domain", "application", "infrastructure", "shared", "scripts"):
            for py_file in sorted((ROOT / layer).glob("*.py")):
                lower = py_file.read_text(encoding="utf-8").lower()
                for term in FORBIDDEN_LEGACY_TERMS:
                    self.assertNotIn(
                        term,
                        lower,
                        f"Legacy term {term!r} found in {layer}/{py_file.name}",
                    )


if __name__ == "__main__":
    unittest.main()
