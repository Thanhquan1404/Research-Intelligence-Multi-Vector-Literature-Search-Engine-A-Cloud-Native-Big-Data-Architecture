"""Stateless string and text normalization utilities."""

from __future__ import annotations

from src.shared.content_sha1_hasher import sha1_digest
from src.shared.filesystem_safe_slugifier import slugify
from src.shared.outline_heading_fuzzy_matcher import fuzzy_match
from src.shared.paper_text_normalizer import norm_text
from src.shared.utf8_cp1251_encoding_repairer import repair_encoding

__all__ = [
    "fuzzy_match",
    "norm_text",
    "repair_encoding",
    "sha1_digest",
    "slugify",
]
