"""Domain service managing adaptive candidate quotas to protect system resources."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QuotaAllocation:
    """Represents candidate quotas for dense and sparse retrieval stages."""

    tier: str
    dense_quota: int
    sparse_quota: int
    total_quota: int
    bypass_cross_encoder: bool = False


class SearchCandidateQuotaPolicy:
    """Evaluates system load signals to assign candidate budgets for retrieval and reranking."""

    def __init__(
        self,
        normal_dense: int = 150,
        normal_sparse: int = 50,
        high_load_dense: int = 15,
        high_load_sparse: int = 5,
        concurrency_threshold: int = 10,
        extreme_concurrency_threshold: int = 50,
    ) -> None:
        self._normal_dense = normal_dense
        self._normal_sparse = normal_sparse
        self._high_load_dense = high_load_dense
        self._high_load_sparse = high_load_sparse
        self._concurrency_threshold = concurrency_threshold
        self._extreme_concurrency_threshold = extreme_concurrency_threshold

    def evaluate(
        self, active_concurrency: int = 0, force_high_load: bool = False
    ) -> QuotaAllocation:
        """Assign candidate quotas based on active load or explicit flag."""
        is_extreme = active_concurrency >= self._extreme_concurrency_threshold
        is_high_load = (
            force_high_load
            or active_concurrency >= self._concurrency_threshold
            or is_extreme
        )

        if is_high_load:
            return QuotaAllocation(
                tier="extreme_load" if is_extreme else "high_load",
                dense_quota=self._high_load_dense,
                sparse_quota=self._high_load_sparse,
                total_quota=self._high_load_dense + self._high_load_sparse,
                bypass_cross_encoder=is_extreme,
            )

        return QuotaAllocation(
            tier="normal",
            dense_quota=self._normal_dense,
            sparse_quota=self._normal_sparse,
            total_quota=self._normal_dense + self._normal_sparse,
            bypass_cross_encoder=False,
        )
