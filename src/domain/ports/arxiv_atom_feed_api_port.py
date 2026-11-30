"""Domain port interface for arXiv Atom XML API operations."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from src.domain.entities.arxiv_paper_metadata import PaperMetadata


@runtime_checkable
class ArxivApiPort(Protocol):
    """Port interface for arXiv Atom XML API connectivity checks and metadata queries."""

    def check_connectivity(self) -> dict[str, Any]:
        """Verify reachability of the arXiv Atom API."""
        ...

    def discover_by_category(
        self,
        category: str,
        max_results: int,
        start: int = 0,
    ) -> list[PaperMetadata]:
        """Discover recent arXiv papers in category sorted by submission date."""
        ...

    def discover_by_category_window(
        self,
        category: str,
        start_date: str,
        end_date: str,
        max_results: int = 200,
        start: int = 0,
    ) -> list[PaperMetadata]:
        """Discover papers in a category within a YYYYMMDDHHMM submittedDate window."""
        ...

    def fetch_metadata_batch(
        self,
        arxiv_ids: list[str],
    ) -> dict[str, PaperMetadata]:
        """Fetch rich Atom metadata for a list of arXiv IDs."""
        ...
