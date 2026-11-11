"""Stateless text normalization, encoding repair, and hashing helpers."""
from __future__ import annotations

import hashlib
import re

_NORM = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s&-]")
_CP1251_INDICATORS = ("вЂ", "в€", "ПЃ", "ПЂ", "О±", "ОІ", "Оі", "Оґ")


def repair_encoding(text: str) -> str:
    """Reverse UTF-8 -> cp1251 misdecoding produced by pypdf on some PDFs."""
    if not text:
        return text
    if not any(ind in text for ind in _CP1251_INDICATORS):
        return text
    try:
        return text.encode("cp1251").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def norm_text(s: str) -> str:
    """Lowercase, strip non-word punctuation (preserving & and -), and collapse spaces."""
    cleaned = _PUNCT.sub(" ", s.lower())
    return _NORM.sub(" ", cleaned).strip()


def fuzzy_match(norm_heading: str, norm_line: str) -> bool:
    """Compare normalized outline heading against a normalized body line."""
    if not norm_heading or not norm_line:
        return False
    if norm_heading == norm_line:
        return True
    if len(norm_heading) < 5:
        return False
    if norm_line.startswith(norm_heading):
        return True
    if abs(len(norm_line) - len(norm_heading)) > 15:
        return False
    return norm_heading in norm_line or norm_line in norm_heading


def slugify(text: str) -> str:
    """Create a filesystem-safe slug up to 40 characters."""
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text))[:40].strip("_") or "x"


def sha1_digest(text: str) -> str:
    """Return a short 10-character SHA-1 hex digest."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
