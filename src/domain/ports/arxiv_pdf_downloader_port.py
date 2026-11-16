"""Domain port interface for downloading and validating raw arXiv PDF binaries."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.domain.entities.paper_download_record import IngestRecord


@runtime_checkable
class PdfDownloaderPort(Protocol):
    """Port interface for downloading and validating raw arXiv PDF binaries."""

    def download_pdf(
        self,
        arxiv_id: str,
        pdf_url: str,
        *,
        force: bool = False,
    ) -> IngestRecord:
        """Download or reuse cached PDF for arxiv_id and return an IngestRecord."""
        ...
