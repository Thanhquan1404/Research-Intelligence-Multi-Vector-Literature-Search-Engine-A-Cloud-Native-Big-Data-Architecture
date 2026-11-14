"""Persistence repository interface for arXiv papers, manifests, and batch summaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.entities.paper_quality_gate_result import QualityGateResult


@runtime_checkable
class DocumentRepositoryPort(Protocol):
    """Port interface for persisting discovery manifests, raw PDFs, and processed JSON."""

    def save_health_report(self, report: list[dict[str, Any]] | dict[str, Any]) -> Path:
        """Persist connectivity health probe report."""
        ...

    def save_discovered_papers(self, papers: list[PaperMetadata]) -> Path:
        """Persist discovered paper metadata manifest."""
        ...

    def load_discovered_papers(self) -> list[PaperMetadata]:
        """Load discovered paper metadata manifest from disk."""
        ...

    def save_access_log(self, records: list[IngestRecord]) -> Path:
        """Persist download records to access log."""
        ...

    def load_access_log(self) -> list[IngestRecord]:
        """Load download records from access log."""
        ...

    def find_raw_pdf(
        self,
        doc_id: str,
        raw_path_hint: str | None = None,
    ) -> Path | None:
        """Locate cached raw PDF on disk for arxiv_id."""
        ...

    def load_v03_document(self, doc_id: str) -> dict[str, Any] | None:
        """Load structured v0.3.json for arxiv_id if it exists."""
        ...

    def save_paper_output(
        self,
        doc_id: str,
        v03_doc: dict[str, Any] | None,
        gate_result: QualityGateResult,
    ) -> Path:
        """Save per-paper v0.3.json and quality_gate.json."""
        ...

    def save_batch_summary(
        self,
        summary: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> tuple[Path, Path]:
        """Persist batch processing _summary.json and _summary.csv."""
        ...

    def list_processed_paper_dirs(self) -> list[Path]:
        """List directories under arxiv_processing containing processed papers."""
        ...

    def load_summary(self) -> dict[str, Any] | None:
        """Load existing _summary.json if available."""
        ...
