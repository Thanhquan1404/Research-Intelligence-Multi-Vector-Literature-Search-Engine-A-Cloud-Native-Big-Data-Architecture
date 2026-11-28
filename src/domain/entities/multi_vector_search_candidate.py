"""Domain entity representing a paper candidate across multi-vector retrieval, fusion, and reranking."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MultiVectorSearchCandidate:
    """Represents a paper candidate moving through the multi-stage retrieval pipeline."""

    arxiv_id: str
    title: str
    abstract_text: str = ""
    primary_category: str = "cs.AI"
    method_summary: str = ""
    chunk_count: int = 0
    ingested_at_utc: str | None = None

    # Dense retrieval attributes
    dense_abstract_distance: float | None = None
    dense_abstract_rank: int | None = None
    dense_method_distance: float | None = None
    dense_method_rank: int | None = None
    dense_rrf_score: float = 0.0

    # Sparse retrieval attributes
    sparse_score: float = 0.0
    sparse_rank: int | None = None

    # Source tracking: 'dense_abstract', 'dense_method', 'sparse_bm25', 'fused_pool'
    source_branches: list[str] = field(default_factory=list)

    # Cross-encoder reranking attributes
    representative_text: str = ""
    cross_encoder_score: float = 0.0
    final_rank: int = 0

    def add_source_branch(self, branch: str) -> None:
        """Record a retrieval branch that surfaced this candidate."""
        if branch not in self.source_branches:
            self.source_branches.append(branch)

    def to_dict(self) -> dict[str, Any]:
        """Convert candidate to dictionary representation."""
        return {
            "arxiv_id": self.arxiv_id,
            "title": self.title,
            "abstract_text": self.abstract_text,
            "primary_category": self.primary_category,
            "method_summary": self.method_summary,
            "dense_abstract_distance": self.dense_abstract_distance,
            "dense_abstract_rank": self.dense_abstract_rank,
            "dense_method_distance": self.dense_method_distance,
            "dense_method_rank": self.dense_method_rank,
            "dense_rrf_score": self.dense_rrf_score,
            "sparse_score": self.sparse_score,
            "sparse_rank": self.sparse_rank,
            "source_branches": list(self.source_branches),
            "cross_encoder_score": self.cross_encoder_score,
            "final_rank": self.final_rank,
        }
