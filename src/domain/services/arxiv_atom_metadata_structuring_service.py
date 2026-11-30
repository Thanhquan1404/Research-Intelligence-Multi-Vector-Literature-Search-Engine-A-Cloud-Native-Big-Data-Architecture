"""Pure domain service structuring arXiv Atom metadata records into Parquet documents."""

from __future__ import annotations

from typing import Any

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.shared.content_sha1_hasher import sha1_digest


class ArxivAtomMetadataStructuringService:
    """Builds canonical Burn-mode Parquet documents and SPECTER2 prompts from Atom metadata."""

    def __init__(self, preprocessor: PaperNlpTextPreprocessor | None = None) -> None:
        self._preprocessor = preprocessor or PaperNlpTextPreprocessor()

    def build_structured_document(
        self,
        paper: PaperMetadata,
    ) -> tuple[dict[str, Any], str]:
        """Return (Parquet-compatible document dict, cleaned title+abstract prompt)."""
        clean_title = " ".join((paper.title or "").split()) or f"arXiv Paper {paper.arxiv_id}"
        clean_abstract = self._preprocessor.clean_text(paper.abstract or "")
        primary_cat = (paper.primary_category or "cs.AI").strip() or "cs.AI"
        all_cats = list(paper.all_categories) if paper.all_categories else [primary_cat]

        abstract_sha1 = sha1_digest(clean_abstract) if clean_abstract else sha1_digest(clean_title)
        body_sections = (
            [
                {
                    "heading": "Abstract",
                    "level": 1,
                    "section_role": {
                        "canonical_role": "abstract",
                        "group": "front_matter",
                    },
                    "char_count": len(clean_abstract),
                    "content_sha1": abstract_sha1,
                    "knowledge": clean_abstract,
                    "subsections": [],
                }
            ]
            if clean_abstract
            else []
        )

        doc = {
            "doc_id": f"arxiv_{paper.arxiv_id}",
            "native_id": paper.arxiv_id,
            "arxiv_id": paper.arxiv_id,
            "schema_version": "0.3.2-arxiv-atom",
            "title": clean_title,
            "primary_category": primary_cat,
            "published_date": paper.published or "",
            "front_matter": {
                "title": clean_title,
                "authors": list(paper.authors),
                "abstract": {"knowledge": clean_abstract},
                "primary_category": primary_cat,
                "all_categories": all_cats,
                "published": paper.published or "",
                "url": paper.url or "",
            },
            "body": body_sections,
            "quality_gate": {
                "status": "accepted",
                "validation_reasons": [],
                "metrics": {
                    "total_chars": len(clean_abstract),
                    "body_sections": len(body_sections),
                    "metadata_only": True,
                },
            },
        }
        return doc, clean_abstract
