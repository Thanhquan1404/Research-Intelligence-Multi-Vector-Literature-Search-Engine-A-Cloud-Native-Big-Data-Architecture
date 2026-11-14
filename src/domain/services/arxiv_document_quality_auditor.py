"""Pure domain Audit v5 structural regression analysis and detection rules."""

from __future__ import annotations

import re
from typing import Any

from src.domain.services.arxiv_section_tree_builder import walk_sections

_ENCODING_MARKERS = ("вЂ", "в€", "ПЃ")
_TRUNCATED_SUFFIXES = ("-", " and", " with", " based", " for", " of")

_APPENDIX_LETTER = re.compile(r"^[A-Z]\.\s+\w")
_APPENDIX_ROMAN = re.compile(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+\w")

_AFFILIATION_RE = re.compile(
    r"^(department|university|school|faculty|college|institute|laboratory|"
    r"center|centre)\s",
    re.IGNORECASE,
)

KNOWN_AUDIT_HEADINGS = {
    "abstract", "introduction", "related work", "related works", "background",
    "preliminaries", "methods", "method", "methodology", "approach",
    "experiments", "experiment", "results", "result", "findings",
    "discussion", "conclusion", "conclusions", "concluding remarks",
    "limitations", "future work", "references", "bibliography",
    "acknowledgments", "acknowledgements", "acknowledgment",
    "appendix", "appendices", "evaluation", "analysis", "summary",
    "observations", "datasets", "dataset", "additional experiments",
    "additional results", "supplementary material", "reproducibility",
    "broader impact", "societal impact", "ethical considerations",
    "experimental setup", "experimental design", "implementation",
    "implementation details", "experimental results", "main results",
    "prior work", "problem formulation", "data availability",
    "code availability", "author contributions", "conflict of interest",
    "funding", "discussion and conclusion", "conclusions and future work",
    "summary and future work", "future directions", "future research",
}


def norm_audit_heading(heading: str) -> str:
    """Normalize a heading for audit matching."""
    return " ".join(heading.lower().strip().rstrip(".:-—– ").split())


def is_audit_garbage_heading(heading: str, content: str) -> bool:
    """Audit v5 detector for unambiguously-not-heading body sections."""
    if not heading:
        return True
    h = heading.strip()

    if _APPENDIX_LETTER.match(h) or _APPENDIX_ROMAN.match(h):
        return False

    if _AFFILIATION_RE.match(h):
        return True

    if h[:1].isdigit() and ("(" in h or ")" in h or "[" in h) and "," in h:
        return True

    words = h.split()
    if len(words) == 1 and h.isupper() and 3 <= len(h) <= 8:
        if norm_audit_heading(h) not in KNOWN_AUDIT_HEADINGS:
            return True

    if (
        len(words) == 1
        and len(h) > 10
        and sum(c.isupper() for c in h) > len(h) * 0.6
    ):
        return True

    if re.search(r"\.\s+[a-z]", h) and len(h) > 20:
        return True

    if content[:10].lower().startswith(("figure ", "table ")):
        return True

    return False


def _has_encoding_corruption(value: Any) -> bool:
    """Recursively check nested structures for mojibake UTF-8/CP1251 markers."""
    if isinstance(value, str):
        return any(marker in value for marker in _ENCODING_MARKERS)
    if isinstance(value, dict):
        return any(
            _has_encoding_corruption(k) or _has_encoding_corruption(v)
            for k, v in value.items()
        )
    if isinstance(value, list):
        return any(_has_encoding_corruption(item) for item in value)
    return False


def audit_fresh_document(arxiv_id: str, doc: dict[str, Any]) -> dict[str, Any]:
    """Run all five Audit v5 structural checks on one fresh v0.3.2 paper dict."""
    issue_types: list[str] = []
    issue_details: list[str] = []
    garbage_examples: list[tuple[str, str, int]] = []
    real_other_examples: list[tuple[str, str, int]] = []

    fm_abs = len(doc["front_matter"]["abstract"].get("knowledge", ""))

    # 1. Duplicate abstract check
    body_headings_norm = [norm_audit_heading(n["heading"]) for n in doc["body"].values()]
    if fm_abs >= 100 and any(
        h == "abstract" or h.startswith("abstract ") for h in body_headings_norm
    ):
        issue_types.append("DUPLICATE_ABSTRACT")
        issue_details.append(f"DUPLICATE_ABSTRACT(fm={fm_abs}c)")

    # 2. Encoding corruption check
    if _has_encoding_corruption(doc):
        issue_types.append("ENCODING_CORRUPTION")
        issue_details.append("ENCODING_CORRUPTION")

    # 3. Garbage top-level heading check (only on 'other' role)
    garbage_count = 0
    for node in doc["body"].values():
        sr = node.get("section_role") or {}
        if sr.get("canonical_role", "other") != "other":
            continue
        h = node.get("heading", "")
        c = node.get("knowledge", "")
        if is_audit_garbage_heading(h, c):
            garbage_count += 1
            garbage_examples.append((arxiv_id, h, len(c)))
    if garbage_count > 0:
        issue_types.append("GARBAGE_HEADING_TOP_LEVEL")
        issue_details.append(f"GARBAGE_HEADING_TOP_LEVEL({garbage_count})")

    # 4. Truncated top-level heading check
    for node in doc["body"].values():
        h = node["heading"].rstrip()
        if h.endswith(_TRUNCATED_SUFFIXES):
            issue_types.append("TRUNCATED_HEADING")
            issue_details.append(f"TRUNCATED_HEADING({h[-30:]!r})")
            break

    # 5. High 'other' ratio dominated by garbage
    all_nodes = list(walk_sections(doc["body"]))
    other_nodes = [
        n
        for n in all_nodes
        if (n.get("section_role") or {}).get("canonical_role") == "other"
    ]
    if len(other_nodes) > 3:
        total_c = sum(len(n.get("knowledge", "")) for n in all_nodes)
        other_c = sum(len(n.get("knowledge", "")) for n in other_nodes)
        other_ratio = other_c / max(total_c, 1)
        garbage_in_other = sum(
            1
            for n in other_nodes
            if is_audit_garbage_heading(n.get("heading", ""), n.get("knowledge", ""))
        )
        if other_ratio > 0.5 and garbage_in_other > 2:
            issue_types.append("HIGH_OTHER_WITH_GARBAGE")
            issue_details.append(
                f"HIGH_OTHER_WITH_GARBAGE({garbage_in_other}g/{len(other_nodes)}n, {other_ratio:.0%})"
            )
        for node in other_nodes:
            h = node.get("heading", "")
            c_len = len(node.get("knowledge", ""))
            if not is_audit_garbage_heading(h, node.get("knowledge", "")) and c_len > 5000:
                real_other_examples.append((arxiv_id, h, c_len))

    return {
        "issue_types": issue_types,
        "issue_details": issue_details,
        "garbage_examples": garbage_examples,
        "real_other_examples": real_other_examples,
    }
