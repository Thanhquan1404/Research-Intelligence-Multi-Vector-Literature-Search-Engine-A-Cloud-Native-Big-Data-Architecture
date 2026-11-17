"""Infrastructure adapter: mock Cross-Encoder reranker using lexical overlap for deterministic testing."""

from __future__ import annotations

from typing import Sequence

from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort


class MockCrossEncoderRerankerAdapter(CrossEncoderRerankerPort):
    """Deterministic offline Cross-Encoder reranker calculating token overlap metrics."""

    def __init__(self, score_scale: float = 10.0) -> None:
        self._scale = score_scale

    def score_pairs(self, query: str, candidate_texts: Sequence[str]) -> list[float]:
        """Compute mock relevance scores based on query term frequency and overlap."""
        query_terms = [t.lower() for t in query.split() if len(t) > 2]
        if not query_terms:
            return [0.5] * len(candidate_texts)

        scores: list[float] = []
        for text in candidate_texts:
            text_lower = text.lower()
            matches = sum(1 for term in query_terms if term in text_lower)
            # Baseline score + overlap bonus in range [-5.0, +5.0]
            ratio = matches / len(query_terms)
            score = (ratio * self._scale) - (self._scale / 2.0)
            scores.append(round(score, 4))

        return scores
