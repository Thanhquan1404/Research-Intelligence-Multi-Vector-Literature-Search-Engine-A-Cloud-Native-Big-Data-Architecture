"""Domain entity representing a multi-vector embedded paper record."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk


@dataclass(frozen=True)
class PaperVectorRecord:
    """Holistic representation of a paper with abstract, method, and chunk vectors."""

    arxiv_id: str
    title: str
    primary_category: str
    paper_vector: list[float]
    abstract_vector: list[float]
    method_vector: list[float] | None = None
    abstract_text: str | None = None
    chunks: list[PaperSemanticChunk] = field(default_factory=list)
    embedding_model: str = "allenai/specter2_base"
    extracted_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    cluster_id: int | None = None
    centroid_distance: float | None = None

    @property
    def chunk_count(self) -> int:
        return len(self.chunks)

    def to_dict(self) -> dict[str, Any]:
        """Convert record to dictionary for persistence or serialization."""
        return {
            "arxiv_id": self.arxiv_id,
            "title": self.title,
            "primary_category": self.primary_category,
            "paper_vector": list(self.paper_vector),
            "abstract_vector": list(self.abstract_vector),
            "abstract_text": self.abstract_text,
            "method_vector": (
                list(self.method_vector) if self.method_vector is not None else None
            ),
            "chunk_count": self.chunk_count,
            "chunks": [c.to_dict() for c in self.chunks],
            "embedding_model": self.embedding_model,
            "extracted_at": self.extracted_at,
            "cluster_id": self.cluster_id,
            "centroid_distance": self.centroid_distance,
        }
