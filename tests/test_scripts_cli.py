"""CLI contract tests: every script supports --help cleanly from any working directory."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"

USER_SCRIPTS = [
    "run_pipeline.py",
    "run_dashboard.py",
    "run_search.py",
    "run_api.py",
    "run_network_benchmark.py",
    "run_worker.py",
    "check_ingestion_worker_gateway.py",
    "run_litsearch_benchmark.py",
    "measure_storage_optimization_1000.py",
    "run_arxiv_100k_scale.py",
]


class ScriptsCliHelpTests(unittest.TestCase):
    def test_all_user_scripts_support_help_from_outside_repo_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as outside_cwd:
            for name in USER_SCRIPTS:
                script_path = SCRIPTS_DIR / name
                self.assertTrue(script_path.exists(), f"Missing script: {script_path}")
                proc = subprocess.run(
                    [sys.executable, str(script_path), "--help"],
                    cwd=outside_cwd,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"{name} --help failed (rc={proc.returncode}): {proc.stderr}",
                )
                self.assertIn("usage:", proc.stdout.lower(), f"{name} missing usage line")
                self.assertIn("Examples:", proc.stdout, f"{name} missing concrete usage examples")


if __name__ == "__main__":
    unittest.main()
