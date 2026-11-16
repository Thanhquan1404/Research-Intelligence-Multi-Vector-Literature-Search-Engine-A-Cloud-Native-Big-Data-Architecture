"""Stateless regular-expression cleaner for scientific citations and formatting clutter."""

from __future__ import annotations

import re

# Numeric citations: [1], [1, 2], [1-4], [ 12 , 15 ]
_CITATION_NUMERIC_RE = re.compile(r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]")

# Author-year citations: (Vaswani et al., 2017), (Loshchilov & Hutter, 2019), (Smith, 2020; Jones, 2021)
_CITATION_AUTHOR_YEAR_RE = re.compile(
    r"\((?:[A-Za-z\-]+(?:\s+(?:et\s+al\.?|and|&)\s+[A-Za-z\-]+|\s+et\s+al\.?)?,?\s*(?:19|20)\d{2}[a-z]?(?:;\s*)?)+\)"
)

# Inline equation identifiers at line ends or isolated: (1), (2.3)
_EQUATION_IDENTIFIER_RE = re.compile(r"\(\s*\d+(?:\.\d+)*\s*\)")

# Structural section numbering: '3.1 Methods', 'IV. EXPERIMENTAL SETUP'
_SECTION_NUMBERING_RE = re.compile(r"^(?:\d+(?:\.\d+)*|[A-ZIVXLC]+\.)\s+")


def clean_citation_and_boilerplate(text: str) -> str:
    """Remove inline bracket citations, author-year parentheses, and structural prefixes."""
    if not text:
        return ""

    # 1. Strip bracket citations and author-year citations
    text = _CITATION_NUMERIC_RE.sub("", text)
    text = _CITATION_AUTHOR_YEAR_RE.sub("", text)
    text = _EQUATION_IDENTIFIER_RE.sub("", text)

    # 2. Strip section numbers from lines
    lines: list[str] = []
    for line in text.split("\n"):
        cleaned_line = _SECTION_NUMBERING_RE.sub("", line.strip())
        if cleaned_line:
            lines.append(cleaned_line)

    combined = " ".join(lines)
    # 3. Collapse orphaned punctuation before periods, commas, colons
    combined = re.sub(r"\s+([.,;:?!])", r"\1", combined)
    # 4. Standardize whitespace
    return re.sub(r"\s+", " ", combined).strip()
