"""Domain port protocol defining multi-vector and sparse paper retrieval boundaries."""

from __future__ import annotations

from typing import Protocol

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate


class MultiVectorPaperRetrieverPort(Protocol):
    """Port for retrieving paper candidates across dense and sparse representations."""

    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers ranked by cosine distance on abstract_vector."""
        ...

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers ranked by cosine distance on method_vector."""
        ...

    def search_by_text_bm25(
        self, query_text: str, limit: int = 10
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers using sparse BM25 / lexical full-text matching."""
        ...
