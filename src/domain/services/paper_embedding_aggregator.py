"""Domain service for fusing abstract and method section embeddings into a unified paper representation."""

from __future__ import annotations

from typing import Sequence

from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)
from src.shared.vector_cosine_math import compute_centroid, l2_normalize


class PaperEmbeddingAggregator:
    """Fuses abstract and method chunk vectors into an L2-normalized holistic paper vector."""

    def __init__(
        self,
        alpha: float = 0.6,
        integrity_gate: VectorMathematicalIntegrityGate | None = None,
    ) -> None:
        """Initialize aggregator with weighting factor alpha in [0.0, 1.0] for abstract vs methods."""
        if not (0.0 <= alpha <= 1.0):
            raise ValueError(f"Alpha must be between 0.0 and 1.0, got {alpha}")
        self._alpha = alpha
        self._gate = integrity_gate or VectorMathematicalIntegrityGate()

    def aggregate(
        self,
        arxiv_id: str,
        title: str,
        primary_category: str,
        abstract_vector: Sequence[float],
        chunks: Sequence[PaperSemanticChunk],
        embedding_model: str = "allenai/specter2_base",
        abstract_text: str | None = None,
        method_vector_override: Sequence[float] | None = None,
    ) -> PaperVectorRecord:
        """Create an aggregated PaperVectorRecord with strictly validated unit vectors."""
        dim = len(abstract_vector) if abstract_vector else 768
        norm_abstract = l2_normalize(abstract_vector)

        # Validate abstract vector
        abs_check = self._gate.validate(norm_abstract)
        if not abs_check.passed:
            raise ValueError(f"Abstract vector integrity check failed: {abs_check.reason}")

        norm_method: list[float] | None = None
        if method_vector_override is not None:
            norm_method = l2_normalize(method_vector_override)
            method_check = self._gate.validate(norm_method)
            if not method_check.passed:
                raise ValueError(
                    f"Method vector integrity check failed: {method_check.reason}"
                )
        elif chunks:
            chunk_vectors = [c.vector for c in chunks if c.vector]
            if chunk_vectors:
                pooled_method = compute_centroid(chunk_vectors)
                norm_method = l2_normalize(pooled_method)
                method_check = self._gate.validate(norm_method)
                if not method_check.passed:
                    raise ValueError(
                        f"Method vector integrity check failed: {method_check.reason}"
                    )

        # Convex fusion
        if norm_method is not None:
            fused = [
                self._alpha * a + (1.0 - self._alpha) * m
                for a, m in zip(norm_abstract, norm_method)
            ]
            norm_paper = l2_normalize(fused)
        else:
            norm_paper = list(norm_abstract)

        paper_check = self._gate.validate(norm_paper)
        if not paper_check.passed:
            raise ValueError(f"Paper vector integrity check failed: {paper_check.reason}")

        return PaperVectorRecord(
            arxiv_id=arxiv_id,
            title=title,
            primary_category=primary_category,
            paper_vector=norm_paper,
            abstract_vector=list(norm_abstract),
            method_vector=list(norm_method) if norm_method is not None else None,
            abstract_text=abstract_text,
            chunks=list(chunks),
            embedding_model=embedding_model,
        )
