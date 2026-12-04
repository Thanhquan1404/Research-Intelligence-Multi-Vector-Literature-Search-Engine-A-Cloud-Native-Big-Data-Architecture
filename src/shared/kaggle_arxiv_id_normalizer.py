"""Stateless helpers for normalizing Kaggle arXiv dataset IDs and author lists."""

from __future__ import annotations

import ast
import re

_LEGACY_ARCHIVE_ID_RE = re.compile(r"^([a-zA-Z\-]+)-(\d{7}(?:v\d+)?)$")


def normalize_kaggle_arxiv_id(raw_id: str) -> str:
    """Normalize Kaggle CSV arXiv ID into canonical arXiv identifier.

    Examples:
        'abs-2606.06332v1' -> '2606.06332v1'
        'cs-9308101v1'     -> 'cs/9308101v1'
        '2401.12345v1'     -> '2401.12345v1'
    """
    cleaned = (raw_id or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("abs-"):
        return cleaned[4:].strip()
    legacy_match = _LEGACY_ARCHIVE_ID_RE.match(cleaned)
    if legacy_match:
        return f"{legacy_match.group(1)}/{legacy_match.group(2)}"
    return cleaned


def parse_kaggle_authors(raw_authors: str) -> list[str]:
    """Parse Kaggle CSV authors field (Python list literal or comma-separated string)."""
    cleaned = (raw_authors or "").strip()
    if not cleaned:
        return []
    if cleaned.startswith("[") and cleaned.endswith("]"):
        try:
            parsed = ast.literal_eval(cleaned)
            if isinstance(parsed, list):
                return [str(a).strip() for a in parsed if str(a).strip()]
        except (ValueError, SyntaxError):
            pass
    return [part.strip().strip("'\"") for part in cleaned.split(",") if part.strip()]
