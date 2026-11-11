"""Domain port interfaces (Dependency Inversion boundaries).

All external I/O (HTTP, PDF binary parsing, filesystem persistence, telemetry)
is defined here via ``Protocol`` classes implemented in ``infrastructure/``.
This module intentionally contains zero external I/O imports.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from domain.models import (
    IngestRecord,
    PaperMetadata,
    QualityGateResult,
    Section,
)


@runtime_checkable
class ArxivApiPort(Protocol):
    """Port for arXiv Atom XML API connectivity checks and metadata queries."""

    def check_connectivity(self) -> dict[str, Any]:
        """Verify reachability of the arXiv Atom API."""
        ...

    def discover_by_category(
        self,
        category: str,
        max_results: int,
    ) -> list[PaperMetadata]:
        """Discover recent arXiv papers in ``category`` sorted by submission date."""
        ...

    def fetch_metadata_batch(
        self,
        arxiv_ids: list[str],
    ) -> dict[str, PaperMetadata]:
        """Fetch rich Atom metadata for a list of arXiv IDs."""
        ...


@runtime_checkable
class PdfDownloaderPort(Protocol):
    """Port for downloading and validating raw arXiv PDF binaries."""

    def download_pdf(
        self,
        arxiv_id: str,
        pdf_url: str,
        *,
        force: bool = False,
    ) -> IngestRecord:
        """Download or reuse cached PDF for ``arxiv_id`` and return an ``IngestRecord``."""
        ...


@runtime_checkable
class PdfExtractorPort(Protocol):
    """Port for extracting full text and structured sections from PDF files."""

    def extract_full_text(self, pdf_path: Path) -> str:
        """Extract repaired plain text across all pages of ``pdf_path``."""
        ...

    def extract_sections(
        self,
        pdf_path: Path,
        full_text: str | None = None,
    ) -> tuple[list[Section], str]:
        """Extract top-level/nested ``Section`` tree and method label (outline/text/none)."""
        ...


@runtime_checkable
class DocumentRepositoryPort(Protocol):
    """Port for persisting discovery manifests, raw/extracted artifacts, and processed JSON."""

    def save_health_report(self, report: dict[str, Any]) -> Path:
        ...

    def save_discovered_papers(self, papers: list[PaperMetadata]) -> Path:
        ...

    def load_discovered_papers(self) -> list[PaperMetadata]:
        ...

    def save_access_log(self, records: list[IngestRecord]) -> Path:
        ...

    def load_access_log(self) -> list[IngestRecord]:
        ...

    def save_extracted_text(
        self,
        arxiv_id: str,
        source_url: str,
        text: str,
    ) -> Path:
        ...

    def find_raw_pdf(
        self,
        doc_id: str,
        raw_path_hint: str | None = None,
    ) -> Path | None:
        ...

    def load_v03_document(self, doc_id: str) -> dict[str, Any] | None:
        ...

    def save_paper_output(
        self,
        doc_id: str,
        v03_doc: dict[str, Any] | None,
        gate_result: QualityGateResult,
    ) -> Path:
        ...

    def save_batch_summary(
        self,
        summary: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> tuple[Path, Path]:
        ...

    def list_processed_paper_dirs(self) -> list[Path]:
        ...

    def load_summary(self) -> dict[str, Any] | None:
        ...


@runtime_checkable
class EventEmitterPort(Protocol):
    """Port for emitting structured pipeline progress events."""

    def emit(self, event_type: str, **data: Any) -> None:
        """Emit an event payload."""
        ...

    def close(self) -> None:
        """Flush and release any underlying event writer resources."""
        ...


class NullEventEmitter:
    """No-op event emitter for headless/test execution."""

    def emit(self, event_type: str, **data: Any) -> None:
        return None

    def close(self) -> None:
        return None
