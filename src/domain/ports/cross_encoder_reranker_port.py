"""Domain port protocol defining Cross-Encoder reranking boundaries."""

from __future__ import annotations

from typing import Protocol, Sequence


class CrossEncoderRerankerPort(Protocol):
    """Port for deep joint query-document cross-attention scoring."""

    def score_pairs(
        self, query: str, candidate_texts: Sequence[str]
    ) -> list[float]:
        """Compute joint cross-encoder relevance scores for (query, document) pairs."""
        ...
