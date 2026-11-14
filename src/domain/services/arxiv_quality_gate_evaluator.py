"""Pure domain quality gate evaluation and conservative post-filtering (v1.9)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.paper_quality_gate_result import QualityGateResult
from src.domain.services.arxiv_section_tree_builder import walk_sections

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
    """Remove unambiguously non-heading top-level entries from doc['body']."""
    removed = 0
    for key in list(doc["body"].keys()):
        node = doc["body"][key]
        heading = node.get("heading", key)
        if is_definitely_garbage_heading(heading):
            del doc["body"][key]
            removed += 1
    return removed


def apply_post_filters(doc: dict[str, Any]) -> tuple[int, int]:
    """Run all hard post-filters in place and return (n_abstract, n_garbage)."""
    return post_filter_abstract(doc), post_filter_garbage(doc)


def make_gate_result(status: str, reasons: list[str], **metrics: Any) -> QualityGateResult:
    """Construct a timestamped QualityGateResult."""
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
    """Evaluate IMRaD completeness and extraction health for a v0.3.2 paper."""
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
