"""Domain port interface for extracting plain text and structured sections from PDFs."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from src.domain.entities.hierarchical_paper_section import Section


@runtime_checkable
class PdfExtractorPort(Protocol):
    """Port interface for extracting full text and structured sections from PDF files."""

    def extract_full_text(self, pdf_path: Path) -> str:
        """Extract repaired plain text across all pages of pdf_path."""
        ...

    def extract_sections(
        self,
        pdf_path: Path,
        full_text: str | None = None,
    ) -> tuple[list[Section], str]:
        """Extract Section tree and method label (outline/text/none)."""
        ...
