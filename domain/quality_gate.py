"""Pure domain quality gate, post-filtering (``v1.9``), and audit (``v5``) rules.

Contains zero external I/O.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from domain.models import QualityGateResult, Section
from domain.section_tree import walk_sections

CORE_GROUPS = {"background", "method", "result", "conclusion"}
REQUIRED_GROUPS = {"background", "method", "result", "conclusion"}

_SIGNATURE_PATTERNS = {
    "background": [
        r"introduction", r"related\s+work", r"background",
        r"motivation", r"preliminar",
    ],
    "method": [
        r"method", r"approach", r"framework", r"architecture",
        r"model", r"design", r"implementation", r"algorithm",
    ],
    "result": [
        r"results?", r"experiments?", r"evaluation", r"findings?",
        r"analys[ie]s", r"observation", r"benchmark", r"comparison",
        r"ablation", r"empirical",
    ],
    "conclusion": [
        r"conclusions?", r"discussion", r"summary", r"limitations?",
        r"final remarks?", r"closing remarks?", r"takeaways?",
        r"reflections?", r"future\s+work", r"concluding",
    ],
}

_AFFILIATION_STARTS = (
    "department of ", "department", "university of ", "university",
    "school of ", "faculty of ", "college of ", "institute of ",
    "laboratory of ", "center for ", "centre for ",
)

_AFFILIATION_RE = re.compile(
    r"^(department|university|school|faculty|college|institute|laboratory|"
    r"center|centre)\s",
    re.IGNORECASE,
)

_APPENDIX_LETTER = re.compile(r"^[A-Z]\.\s+\w")
_APPENDIX_ROMAN = re.compile(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+\w")
_TABLE_ROW = re.compile(r"^\d+\s+[A-Z][A-Za-z0-9]*\s*[\(,]")
_SENTENCE_END = re.compile(r"\.\s+[A-Z]")

_ENCODING_MARKERS = ("вЂ", "в€", "ПЃ")
_TRUNCATED_SUFFIXES = ("-", " and", " with", " based", " for", " of")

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


def is_definitely_garbage_heading(heading: str) -> bool:
    """Conservative hard post-filter check for unambiguously non-heading nodes."""
    if not heading or len(heading) < 2:
        return True

    if _APPENDIX_LETTER.match(heading) or _APPENDIX_ROMAN.match(heading):
        return False

    hl = heading.lower().strip()
    if hl.startswith(_AFFILIATION_STARTS):
        return True
    if ("university" in hl or "department of" in hl) and hl.endswith(
        (" and", " with", " for", " of")
    ):
        return True

    if _TABLE_ROW.match(heading):
        return True
    if heading[:1].isdigit() and ("(" in heading or ")" in heading) and "," in heading:
        return True

    words = heading.split()
    if len(words) == 1 and heading.isupper() and 3 <= len(heading) <= 8:
        if heading.lower() not in {"abstract", "appendix", "references", "introduction"}:
            return True

    if (
        len(words) == 1
        and len(heading) > 10
        and sum(c.isupper() for c in heading) > len(heading) * 0.6
    ):
        return True

    if _SENTENCE_END.search(heading) and len(heading) > 40:
        return True

    return False


def post_filter_abstract(doc: dict[str, Any]) -> int:
    """Remove duplicate top-level abstract sections when front_matter abstract exists."""
    if not doc["front_matter"]["abstract"].get("knowledge", "").strip():
        return 0
    removed = 0
    for key in list(doc["body"].keys()):
        heading = doc["body"][key].get("heading", key)
        h = re.sub(r"^[\divxlc]+\.\s*", "", heading.lower().strip())
        if h.startswith("abstract"):
            del doc["body"][key]
            removed += 1
    return removed


def post_filter_garbage(doc: dict[str, Any]) -> int:
    """Remove unambiguously non-heading top-level entries from ``doc['body']``."""
    removed = 0
    for key in list(doc["body"].keys()):
        node = doc["body"][key]
        heading = node.get("heading", key)
        if is_definitely_garbage_heading(heading):
            del doc["body"][key]
            removed += 1
    return removed


def apply_post_filters(doc: dict[str, Any]) -> tuple[int, int]:
    """Run all hard post-filters in place and return ``(n_abstract, n_garbage)``."""
    return post_filter_abstract(doc), post_filter_garbage(doc)


def make_gate_result(status: str, reasons: list[str], **metrics: Any) -> QualityGateResult:
    """Construct a timestamped ``QualityGateResult``."""
    return QualityGateResult(
        status=status,
        validation_reasons=reasons,
        metrics=metrics,
        evaluated_at=datetime.now(timezone.utc).isoformat(),
    )


def evaluate_quality(
    doc: dict[str, Any],
    sections_flat: list[Section],
    full_text: str,
    *,
    min_total_chars: int = 1000,
    min_abstract_chars: int = 100,
    min_core_chars: int = 5000,
    min_body_core_ratio: float = 0.25,
    max_unknown_sections: int = 5,
) -> QualityGateResult:
    """Evaluate IMRaD completeness and extraction health for a ``v0.3.2`` paper."""
    reasons: list[str] = []
    total_chars = len(full_text)
    if total_chars < min_total_chars:
        return make_gate_result(
            "quarantined",
            ["EXTRACTED_TEXT_TOO_SHORT"],
            total_chars=total_chars,
            sections_found=len(sections_flat),
        )
    if not sections_flat:
        return make_gate_result(
            "quarantined",
            ["NO_SECTIONS_DETECTED"],
            total_chars=total_chars,
            sections_found=0,
        )

    fm = doc["front_matter"]
    if not fm.get("title"):
        reasons.append("NO_TITLE")
    if not fm.get("authors"):
        reasons.append("NO_AUTHORS")
    if len(fm["abstract"]["knowledge"]) < min_abstract_chars:
        reasons.append("NO_ABSTRACT")

    by_role: dict[str, int] = {}
    by_group: dict[str, int] = {}
    unknown_heavy = 0
    empty_sections = 0
    core_chars = 0
    appendix_chars = 0
    other_body_chars = 0

    for node in walk_sections(doc["body"]):
        sr = node.get("section_role") or {}
        role = sr.get("canonical_role", "other")
        group = sr.get("role_group", "other")
        by_role[role] = by_role.get(role, 0) + 1
        by_group[group] = by_group.get(group, 0) + 1
        n_chars = len(node.get("knowledge", ""))
        if n_chars == 0:
            empty_sections += 1
        if group in CORE_GROUPS:
            core_chars += n_chars
        if role == "appendix":
            appendix_chars += n_chars
        if role == "other" and n_chars > 500:
            unknown_heavy += 1
        if role == "other":
            other_body_chars += n_chars

    present_groups = set(by_group) - {"other"}
    if "experiment" in by_role:
        present_groups.update({"method", "result"})
    if "result" in present_groups and "method" not in present_groups and len(by_role) >= 3:
        present_groups.add("method")

    backfilled: list[str] = []
    for mg in REQUIRED_GROUPS - present_groups:
        for pat in _SIGNATURE_PATTERNS.get(mg, []):
            if re.search(
                rf"^\s*(\d+(?:\.\d+)*\.?\s+)?{pat}\b",
                full_text,
                re.IGNORECASE | re.MULTILINE,
            ):
                present_groups.add(mg)
                backfilled.append(mg)
                break

    missing_groups = sorted(REQUIRED_GROUPS - present_groups)
    imrad_compliant = not missing_groups
    if not imrad_compliant:
        reasons.extend(f"NO_{g.upper()}_GROUP" for g in missing_groups)

    refs_chars = len(doc["back_matter"].get("References", {}).get("knowledge", ""))
    body_chars = max(total_chars - refs_chars - appendix_chars, 1)
    core_ratio_of_body = round(core_chars / body_chars, 4)
    core_ratio = round(core_chars / max(total_chars, 1), 4)

    if core_chars < min_core_chars and core_ratio_of_body < min_body_core_ratio:
        reasons.append("LOW_CORE_TO_TOTAL_RATIO")
    if unknown_heavy > max_unknown_sections and not imrad_compliant:
        reasons.append("TOO_MANY_UNKNOWN_SECTIONS")

    if "NO_TITLE" in reasons and not by_role:
        status = "quarantined"
    elif len(missing_groups) >= 2:
        status = "quarantined"
    elif reasons:
        status = "flagged"
    else:
        status = "accepted"

    return make_gate_result(
        status,
        reasons,
        total_chars=total_chars,
        body_chars=body_chars,
        sections_found=len(sections_flat),
        body_sections=len(list(walk_sections(doc["body"]))),
        sections_by_role=by_role,
        sections_by_group=by_group,
        present_groups=sorted(present_groups),
        backfilled_groups=backfilled,
        imrad_compliant=imrad_compliant,
        missing_groups=missing_groups,
        core_chars=core_chars,
        references_chars=refs_chars,
        appendix_chars=appendix_chars,
        other_body_chars=other_body_chars,
        core_to_total_ratio=core_ratio,
        core_ratio_of_body=core_ratio_of_body,
        unknown_heavy_sections=unknown_heavy,
        empty_sections=empty_sections,
    )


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
    """Run all five Audit v5 structural checks on one fresh ``v0.3.2`` paper dict."""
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
