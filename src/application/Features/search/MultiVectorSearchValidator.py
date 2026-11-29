"""Application validator verifying multi-vector search input parameters and business rules."""

from __future__ import annotations

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)


class MultiVectorSearchValidator:
    """Verifies search input sanitization, token length boundaries, and business constraints."""

    def __init__(self, min_query_chars: int = 3, max_query_chars: int = 1000) -> None:
        self._min_chars = min_query_chars
        self._max_chars = max_query_chars

    def validate(self, dto: MultiVectorSearchRequestDTO) -> None:
        """Validate search request DTO.

        Raises:
            ValueError: If input violates business invariants or boundary constraints.
        """
        cleaned_query = dto.query.strip()
        if not cleaned_query:
            raise ValueError("Search query cannot be empty or purely whitespace.")

        if len(cleaned_query) < self._min_chars:
            raise ValueError(
                f"Search query too short: minimum length is {self._min_chars} characters."
            )

        if len(cleaned_query) > self._max_chars:
            raise ValueError(
                f"Search query exceeds maximum length of {self._max_chars} characters."
            )

        if dto.top_k < 1 or dto.top_k > 100:
            raise ValueError(
                f"top_k parameter must be between 1 and 100, got {dto.top_k}."
            )
