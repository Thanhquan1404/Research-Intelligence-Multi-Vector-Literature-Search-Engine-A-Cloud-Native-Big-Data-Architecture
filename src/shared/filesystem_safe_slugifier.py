"""Generates bounded, filesystem-safe alphanumeric slug strings."""

from __future__ import annotations

import re


def slugify(text: str) -> str:
    """Create a filesystem-safe slug up to 40 characters."""
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text))[:40].strip("_") or "x"
