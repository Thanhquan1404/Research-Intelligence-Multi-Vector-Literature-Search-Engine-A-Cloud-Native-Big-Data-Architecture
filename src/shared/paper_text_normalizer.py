"""Normalizes text by lowercasing, stripping punctuation, and collapsing whitespace."""

from __future__ import annotations

import re

_NORM = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s&-]")


def norm_text(s: str) -> str:
    """Lowercase, strip non-word punctuation (preserving & and -), and collapse spaces."""
    cleaned = _PUNCT.sub(" ", s.lower())
    return _NORM.sub(" ", cleaned).strip()
