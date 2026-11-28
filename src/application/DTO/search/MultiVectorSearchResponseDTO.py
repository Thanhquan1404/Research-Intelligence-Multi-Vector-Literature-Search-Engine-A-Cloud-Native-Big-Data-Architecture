"""Data Transfer Objects representing a multi-vector search response."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PaperSearchResultItemDTO(BaseModel):
    """Ranked paper item returned in search response."""

    arxiv_id: str = Field(description="Unique arXiv paper identifier")
    title: str = Field(description="Title of the research paper")
    primary_category: str = Field(default="cs.AI", description="Primary arXiv category")
    abstract_snippet: str = Field(default="", description="280-char truncated abstract snippet")
    abstract_text: str = Field(default="", description="Full abstract text stored in pgvector")
    chunk_count: int = Field(default=0, description="Number of semantic chunks indexed for this paper")
    similarity_score: float | None = Field(
        default=None,
        description="Best dense cosine similarity (0.0-1.0), or None for sparse-only matches",
    )
    ingested_at_utc: str | None = Field(
        default=None, description="ISO timestamp when the paper embedding was stored"
    )
    dense_abstract_rank: int | None = Field(
        default=None, description="1-based rank in dense abstract vector search"
    )
    dense_method_rank: int | None = Field(
        default=None, description="1-based rank in dense method vector search"
    )
    dense_rrf_score: float = Field(
        default=0.0, description="Weighted Reciprocal Rank Fusion score"
    )
    sparse_rank: int | None = Field(
        default=None, description="1-based rank in sparse BM25 search"
    )
    sparse_score: float = Field(
        default=0.0, description="Raw sparse BM25 matching score"
    )
    cross_encoder_score: float = Field(
        default=0.0, description="Joint query-document Cross-Encoder relevance score"
    )
    final_rank: int = Field(description="1-based final reranked position")


class MultiVectorSearchResponseDTO(BaseModel):
    """Output payload for multi-vector search execution."""

    query: str = Field(description="Echo of the input search query")
    top_k: int = Field(description="Number of requested top results")
    quota_tier: str = Field(
        description="Quota tier evaluated for this query ('normal', 'high_load', 'extreme_load')"
    )
    candidates_evaluated: int = Field(
        description="Total candidates evaluated by the Cross-Encoder"
    )
    cross_encoder_bypassed: bool = Field(
        default=False, description="Whether Cross-Encoder reranking was bypassed due to overload"
    )
    timings_ms: dict[str, float] = Field(
        default_factory=dict, description="Stage-by-stage latency metrics in milliseconds"
    )
    results: list[PaperSearchResultItemDTO] = Field(
        default_factory=list, description="Ranked list of top candidate papers"
    )
