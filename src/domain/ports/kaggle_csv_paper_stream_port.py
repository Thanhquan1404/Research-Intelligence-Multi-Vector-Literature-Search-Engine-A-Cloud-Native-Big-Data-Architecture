"""Domain port for bounded chunked streaming of arXiv papers from Kaggle CSV."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator

from src.domain.entities.arxiv_paper_metadata import PaperMetadata


class KaggleCsvPaperStreamPort(ABC):
    """Port yielding bounded chunks of PaperMetadata and byte-offset checkpoints."""

    @abstractmethod
    def stream_chunks(
        self,
        *,
        chunk_size_bytes: int = 8 * 1024 * 1024,
        categories: list[str] | None = None,
        start_byte_offset: int = 0,
    ) -> Iterator[tuple[list[PaperMetadata], int]]:
        """Yield (papers_in_chunk, next_byte_offset) from the CSV source."""
        raise NotImplementedError
