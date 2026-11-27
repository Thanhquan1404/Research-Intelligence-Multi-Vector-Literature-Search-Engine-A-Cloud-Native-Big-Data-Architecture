"""Request DTO for PUT /api/v1/worker/settings."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerSettingsRequestDTO(BaseModel):
    """Validated runtime configuration update payload for the ingestion worker."""

    loop_interval_seconds: int = Field(
        ...,
        ge=60,
        le=86400,
        description="Seconds between scheduled cycles (60s to 86400s).",
    )
    paper_limit: int = Field(
        ...,
        ge=1,
        le=200,
        description="Maximum number of papers to fetch per cycle (1 to 200).",
    )
    categories: list[str] | None = Field(
        default=None,
        description="Optional arXiv category taxonomy list (e.g., ['cs.AI', 'cs.LG']).",
    )
    force_download: bool | None = Field(
        default=None,
        description="Optional override to force re-downloading cached PDFs.",
    )
    run_vectorization: bool | None = Field(
        default=None,
        description="Optional toggle to chain Station 5 SPECTER2 vectorization.",
    )
