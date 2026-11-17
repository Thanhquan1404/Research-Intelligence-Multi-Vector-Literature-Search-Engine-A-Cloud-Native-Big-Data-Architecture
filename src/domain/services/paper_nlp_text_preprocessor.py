"""Domain service for scientific text preprocessing and cleaning."""

from __future__ import annotations

import re
import unicodedata

from src.shared.citation_regex_cleaner import clean_citation_and_boilerplate
from src.shared.utf8_cp1251_encoding_repairer import repair_encoding


class PaperNlpTextPreprocessor:
    """Preprocesses raw extracted scientific paper sections prior to embedding."""

    def __init__(self, preserve_negations: bool = True) -> None:
        self._preserve_negations = preserve_negations

    def clean_text(self, raw_text: str) -> str:
        """Sanitize raw extracted text: repair encoding, clean citations, normalize whitespace."""
        if not raw_text or not raw_text.strip():
            return ""

        # 1. Reverse mojibake from PDF extraction
        repaired = repair_encoding(raw_text)

        # 2. Normalize Unicode (NFKC)
        normalized = unicodedata.normalize("NFKC", repaired)

        # 3. Clean citations, section numbers, equation indices, and boilerplate
        cleaned = clean_citation_and_boilerplate(normalized)

        # 4. Remove non-printable control characters (keep newlines and spaces)
        cleaned = "".join(
            ch for ch in cleaned if unicodedata.category(ch)[0] != "C" or ch in " \t\n"
        )

        # 5. Final whitespace normalization
        return re.sub(r"\s+", " ", cleaned).strip()
