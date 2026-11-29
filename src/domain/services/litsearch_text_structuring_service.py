"""Pure domain service transforming princeton-nlp/LitSearch records into IMRaD documents."""

from __future__ import annotations

import re
from typing import Any

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.services.imrad_section_role_classifier import SectionRoleMapper
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.shared.content_sha1_hasher import sha1_digest

_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+|[IVX]+\.\s+)?"
    r"(Abstract|Introduction|Related Work|Background|Preliminaries|"
    r"Methodology|Methods?|Approach|Proposed (?:Method|Framework|Model|System|Approach)|"
    r"Architecture|Framework|Experiments?|Experimental Setup|Evaluation|"
    r"Results?|Discussion|Conclusions?|Future Work|References|Acknowledgments?)"
    r"(?:\s+[A-Za-z0-9&:\-/]{1,24}){0,4}$",
    re.IGNORECASE,
)


class LitSearchTextStructuringService:
    """Builds canonical structured document dicts and clean abstract/method slices from LitSearch."""

    def __init__(
        self,
        role_mapper: SectionRoleMapper | None = None,
        preprocessor: PaperNlpTextPreprocessor | None = None,
    ) -> None:
        self._mapper = role_mapper or SectionRoleMapper()
        self._preprocessor = preprocessor or PaperNlpTextPreprocessor()

    def _split_full_paper_sections(self, full_paper: str) -> list[Section]:
        """Extract logical IMRaD sections from extracted LitSearch full_paper plain text."""
        if not full_paper or not full_paper.strip():
            return []

        lines = full_paper.splitlines()
        sections: list[Section] = []
        current_heading = "Introduction"
        buffer: list[str] = []

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if len(line) <= 80 and not line.endswith((".", ",", ";")) and _HEADING_RE.match(line):
                body_text = " ".join(buffer).strip()
                if len(body_text) >= 80:
                    sections.append(Section(level=1, heading=current_heading, content=body_text))
                current_heading = line
                buffer = []
            else:
                buffer.append(line)

        tail_text = " ".join(buffer).strip()
        if len(tail_text) >= 80:
            sections.append(Section(level=1, heading=current_heading, content=tail_text))

        if not sections:
            compact = " ".join(l.strip() for l in lines if l.strip())[:16000]
            if compact:
                sections.append(Section(level=1, heading="Full Text Body", content=compact))

        return sections[:24]

    def build_structured_document(
        self,
        *,
        paper_id: str,
        title: str,
        abstract: str,
        full_paper: str = "",
        citations: list[int] | list[str] | None = None,
        category: str = "LitSearch",
    ) -> tuple[dict[str, Any], str, str]:
        """Build Parquet-compatible document dict alongside cleaned abstract and methods text."""
        clean_title = (title or "").strip() or f"LitSearch Paper {paper_id}"
        clean_abstract = self._preprocessor.clean_text(abstract or "")
        if not clean_abstract and full_paper:
            clean_abstract = self._preprocessor.clean_text(full_paper[:2000])

        raw_sections = self._split_full_paper_sections(full_paper)
        body_dicts: list[dict[str, Any]] = []
        method_parts: list[str] = []

        for sec in raw_sections:
            role_cls = self._mapper.classify(sec.heading)
            role_name = str(role_cls.get("canonical_role") or "other")
            role_group = str(role_cls.get("role_group") or "other")
            sec_text = sec.content[:8000]
            body_dicts.append(
                {
                    "heading": sec.heading,
                    "level": sec.level,
                    "section_role": {
                        "canonical_role": role_name,
                        "group": role_group,
                    },
                    "char_count": len(sec_text),
                    "content_sha1": sha1_digest(sec_text),
                    "knowledge": sec_text,
                    "subsections": [],
                }
            )
            if "method" in role_name or "method" in sec.heading.lower():
                method_parts.append(sec_text)

        clean_methods = self._preprocessor.clean_text("\n\n".join(method_parts)) if method_parts else ""
        total_chars = sum(int(b["char_count"]) for b in body_dicts)

        doc = {
            "doc_id": f"arxiv_{paper_id}",
            "native_id": paper_id,
            "arxiv_id": paper_id,
            "schema_version": "0.3.2-litsearch",
            "title": clean_title,
            "primary_category": category,
            "front_matter": {
                "title": clean_title,
                "authors": [],
                "abstract": {"knowledge": clean_abstract},
                "primary_category": category,
                "all_categories": [category],
                "citations_count": len(citations or []),
            },
            "body": body_dicts,
            "quality_gate": {
                "status": "accepted",
                "validation_reasons": [],
                "metrics": {
                    "total_chars": total_chars,
                    "body_sections": len(body_dicts),
                },
            },
        }
        return doc, clean_abstract, clean_methods
