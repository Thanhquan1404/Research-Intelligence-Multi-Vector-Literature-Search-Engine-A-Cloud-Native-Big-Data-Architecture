"""Data Transfer Object representing a multi-vector search request."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MultiVectorSearchRequestDTO(BaseModel):
    """Input payload for multi-vector search query."""

    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Natural language scientific search query.",
        examples=["deep learning transformer attention mechanisms"],
    )
    top_k: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of top-ranked paper candidates to return.",
    )
    force_high_load: bool = Field(
        default=False,
        description="Explicit flag to enforce high-load / eco candidate quotas.",
    )
