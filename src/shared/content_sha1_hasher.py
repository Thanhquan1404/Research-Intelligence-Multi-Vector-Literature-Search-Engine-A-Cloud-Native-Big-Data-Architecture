"""Computes short 10-character SHA-1 hex digests for document URLs and strings."""

from __future__ import annotations

import hashlib


def sha1_digest(text: str) -> str:
    """Return a short 10-character SHA-1 hex digest."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
