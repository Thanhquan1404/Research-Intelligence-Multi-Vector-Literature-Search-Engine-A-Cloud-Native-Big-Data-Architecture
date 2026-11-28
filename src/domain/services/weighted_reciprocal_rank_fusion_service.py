"""Domain service implementing Weighted Reciprocal Rank Fusion (Weighted RRF)."""

from __future__ import annotations

from typing import Sequence

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate


class WeightedReciprocalRankFusionService:
    """Combines candidate rankings across distinct vector spaces via rank-based fusion.

    Implements:
        RRF_Score(d) = sum_{b in Branches} ( w_b * (1.0 / (k + rank_b(d))) )

    Eliminates raw score scale mismatch between abstract and method representation spaces.
    """

    def __init__(
        self,
        weight_abstract: float = 0.6,
        weight_methods: float = 0.4,
        k: int = 60,
    ) -> None:
        if weight_abstract < 0.0 or weight_methods < 0.0:
            raise ValueError("Branch weights must be non-negative.")
        if weight_abstract + weight_methods == 0.0:
            raise ValueError("Sum of weights cannot be zero.")
        if k <= 0:
            raise ValueError(f"Smoothing constant k must be positive, got {k}")

        self._w_abs = weight_abstract
        self._w_meth = weight_methods
        self._k = k

    @property
    def weight_abstract(self) -> float:
        return self._w_abs

    @property
    def weight_methods(self) -> float:
        return self._w_meth

    @property
    def k(self) -> int:
        return self._k

    def fuse(
        self,
        abstract_candidates: Sequence[MultiVectorSearchCandidate],
        method_candidates: Sequence[MultiVectorSearchCandidate],
        limit: int = 30,
    ) -> list[MultiVectorSearchCandidate]:
        """Fuse dense abstract and methods candidate lists using Weighted RRF."""
        # Index candidates by arxiv_id
        candidate_pool: dict[str, MultiVectorSearchCandidate] = {}

        # 1. Process Abstract Branch (1-based ranks)
        for rank, cand in enumerate(abstract_candidates, start=1):
            cand.dense_abstract_rank = rank
            cand.add_source_branch("dense_abstract")
            candidate_pool[cand.arxiv_id] = cand

        # 2. Process Method Branch (ignore non-positive cosine similarity when distance >= 1.0)
        filtered_methods = [
            cand
            for cand in method_candidates
            if cand.dense_method_distance is None or cand.dense_method_distance < 1.0
        ]
        for rank, cand in enumerate(filtered_methods, start=1):
            cand.dense_method_rank = rank
            cand.add_source_branch("dense_method")
            if cand.arxiv_id in candidate_pool:
                existing = candidate_pool[cand.arxiv_id]
                existing.dense_method_rank = rank
                existing.dense_method_distance = cand.dense_method_distance
                if not existing.method_summary and cand.method_summary:
                    existing.method_summary = cand.method_summary
                existing.add_source_branch("dense_method")
            else:
                candidate_pool[cand.arxiv_id] = cand

        # 3. Calculate Weighted RRF Scores
        for cand in candidate_pool.values():
            rrf_score = 0.0
            if cand.dense_abstract_rank is not None:
                rrf_score += self._w_abs * (1.0 / (self._k + cand.dense_abstract_rank))
            if cand.dense_method_rank is not None:
                rrf_score += self._w_meth * (1.0 / (self._k + cand.dense_method_rank))
            cand.dense_rrf_score = rrf_score

        # 4. Sort candidates descending by RRF score
        fused = sorted(candidate_pool.values(), key=lambda c: c.dense_rrf_score, reverse=True)
        return fused[:limit]
