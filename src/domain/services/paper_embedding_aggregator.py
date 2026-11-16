"""Domain service for fusing abstract and method section embeddings into a unified paper representation."""

from __future__ import annotations

from typing import Sequence

from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.shared.vector_cosine_math import compute_centroid, l2_normalize


class PaperEmbeddingAggregator:
    """Fuses abstract and method chunk vectors into an L2-normalized holistic paper vector."""

    def __init__(self, alpha: float = 0.6) -> None:
        """Initialize aggregator with weighting factor alpha in [0.0, 1.0] for abstract vs methods."""
        if not (0.0 <= alpha <= 1.0):
            raise ValueError(f"Alpha must be between 0.0 and 1.0, got {alpha}")
        self._alpha = alpha

    def aggregate(
        self,
        arxiv_id: str,
        title: str,
        primary_category: str,
        abstract_vector: Sequence[float],
        chunks: Sequence[PaperSemanticChunk],
        embedding_model: str = "allenai/specter2_base",
    ) -> PaperVectorRecord:
        """Create an aggregated PaperVectorRecord with normalized vectors."""
        dim = len(abstract_vector) if abstract_vector else 768
        norm_abstract = l2_normalize(abstract_vector)

        # Compute pooled method vector from chunks
        if chunks:
            chunk_vectors = [c.vector for c in chunks if c.vector]
            pooled_method = (
                compute_centroid(chunk_vectors)
                if chunk_vectors
                else [0.0] * dim
            )
            norm_method = l2_normalize(pooled_method)
        else:
            norm_method = [0.0] * dim

        # Convex fusion
        has_abstract = any(x != 0.0 for x in norm_abstract)
        has_method = any(x != 0.0 for x in norm_method)

        if has_abstract and has_method:
            fused = [
                self._alpha * a + (1.0 - self._alpha) * m
                for a, m in zip(norm_abstract, norm_method)
            ]
            norm_paper = l2_normalize(fused)
        elif has_abstract:
            norm_paper = list(norm_abstract)
        elif has_method:
            norm_paper = list(norm_method)
        else:
            norm_paper = [0.0] * dim

        return PaperVectorRecord(
            arxiv_id=arxiv_id,
            title=title,
            primary_category=primary_category,
            paper_vector=norm_paper,
            abstract_vector=list(norm_abstract),
            method_vector=list(norm_method),
            chunks=list(chunks),
            embedding_model=embedding_model,
        )
