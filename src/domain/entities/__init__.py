"""Pure domain entities for the arXiv pipeline."""

from __future__ import annotations

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.entities.paper_quality_gate_result import QualityGateResult

__all__ = [
    "IngestRecord",
    "PaperMetadata",
    "QualityGateResult",
    "Section",
]
