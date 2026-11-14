"""Outcome record entity from downloading an arXiv paper PDF binary."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class IngestRecord:
    """Outcome of downloading an arXiv PDF document."""

    native_id: str
    document_url: str
    status: int | None = None
    error: str | None = None
    raw_path: str | None = None
    bytes_size: int = 0
    source: str = "arxiv"

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "native_id": self.native_id,
            "document_url": self.document_url,
            "status": self.status,
            "error": self.error,
            "raw_path": self.raw_path,
            "bytes_size": self.bytes_size,
        }
