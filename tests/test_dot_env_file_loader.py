"""Unit tests for dot_env_file_loader utility."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from src.shared.dot_env_file_loader import load_dot_env


class TestDotEnvFileLoader(unittest.TestCase):
    """Test .env file parsing, quote handling, and environment population."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self._env_path = Path(self._temp_dir.name) / ".env"

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def test_parses_basic_key_value(self) -> None:
        self._env_path.write_text("TEST_KEY_A=hello\nTEST_KEY_B=world\n", encoding="utf-8")
        parsed = load_dot_env(self._env_path, override=True)
        self.assertEqual(parsed["TEST_KEY_A"], "hello")
        self.assertEqual(parsed["TEST_KEY_B"], "world")
        self.assertEqual(os.environ.get("TEST_KEY_A"), "hello")

    def test_handles_comments_and_blank_lines(self) -> None:
        content = """
        # This is a comment
        
        KEY_ALPHA=active_val
        # Another comment
        KEY_BETA=12345 # inline comment
        """
        self._env_path.write_text(content, encoding="utf-8")
        parsed = load_dot_env(self._env_path, override=True)
        self.assertEqual(parsed["KEY_ALPHA"], "active_val")
        self.assertEqual(parsed["KEY_BETA"], "12345")

    def test_handles_quoted_strings(self) -> None:
        content = """
        DOUBLE_QUOTED="hello # world"
        SINGLE_QUOTED='single value'
        export EXPORT_VAR=100
        """
        self._env_path.write_text(content, encoding="utf-8")
        parsed = load_dot_env(self._env_path, override=True)
        self.assertEqual(parsed["DOUBLE_QUOTED"], "hello # world")
        self.assertEqual(parsed["SINGLE_QUOTED"], "single value")
        self.assertEqual(parsed["EXPORT_VAR"], "100")

    def test_nonexistent_file_returns_empty(self) -> None:
        missing_path = Path(self._temp_dir.name) / "nonexistent.env"
        parsed = load_dot_env(missing_path)
        self.assertEqual(parsed, {})


if __name__ == "__main__":
    unittest.main()
