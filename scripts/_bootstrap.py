"""Resolve repository root onto ``sys.path`` for standalone script execution."""

from __future__ import annotations

import sys
from pathlib import Path


def ensure_project_root() -> Path:
    """Ensure the repository root directory is at the front of ``sys.path``."""
    root = Path(__file__).resolve().parent.parent
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root


PROJECT_ROOT = ensure_project_root()
