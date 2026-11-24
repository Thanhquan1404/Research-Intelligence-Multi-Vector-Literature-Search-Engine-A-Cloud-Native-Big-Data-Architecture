"""Resolve repository root and src directory onto sys.path for standalone script execution."""

from __future__ import annotations

import sys
from pathlib import Path


def ensure_project_paths() -> Path:
    """Ensure repository root and src/ are at the front of sys.path."""
    root = Path(__file__).resolve().parent.parent
    root_str = str(root)
    src_str = str(root / "src")

    if src_str not in sys.path:
        sys.path.insert(0, src_str)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root


PROJECT_ROOT = ensure_project_paths()

try:
    from src.shared.dot_env_file_loader import load_dot_env

    load_dot_env(PROJECT_ROOT / ".env", override=False)
except Exception:
    pass

