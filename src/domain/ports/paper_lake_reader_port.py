"""Domain port interface for reading structured paper documents from a data lake."""

from __future__ import annotations

from typing import Any, Protocol


class PaperLakeReaderPort(Protocol):
    """Port for streaming or reading structured documents from a data lake or storage."""

    def read_paper_records(
        self,
        limit: int | None = None,
        skip_arxiv_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Read structured paper records from the data lake source."""
        ...


class NullPaperLakeReader(PaperLakeReaderPort):
    """No-op paper lake reader."""

    def read_paper_records(
        self,
        limit: int | None = None,
        skip_arxiv_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        return []
