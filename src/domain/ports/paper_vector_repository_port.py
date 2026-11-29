"""Domain port interface for paper vector persistence and similarity querying."""

from __future__ import annotations

from typing import Any, Protocol

from src.domain.entities.paper_vector_record import PaperVectorRecord


class PaperVectorRepositoryPort(Protocol):
    """Persistence port for paper multi-vectors and semantic chunks."""

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        """Persist or upsert a full paper vector record with chunks."""
        ...

    def save_paper_vectors_batch(self, records: list[PaperVectorRecord]) -> int:
        """Persist or upsert a batch of paper vector records in one transaction."""
        ...

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        """Check if an embedding record already exists for the given paper."""
        ...

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        """Retrieve the persisted paper vector record by arXiv ID."""
        ...

    def search_similar_papers(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search papers by cosine distance on paper_vector."""
        ...

    def search_similar_chunks(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search granular chunks by cosine distance on chunk_vector."""
        ...


class NullPaperVectorRepository(PaperVectorRepositoryPort):
    """No-op paper vector repository implementation."""

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        pass

    def save_paper_vectors_batch(self, records: list[PaperVectorRecord]) -> int:
        return len(records)

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        return False

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        return None

    def search_similar_papers(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []

    def search_similar_chunks(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []
