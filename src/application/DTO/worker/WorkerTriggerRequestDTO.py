"""Request DTO for POST /api/v1/worker/trigger."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerTriggerRequestDTO(BaseModel):
    """Optional per-trigger override parameters for an immediate ingestion cycle."""

    paper_limit: int | None = Field(default=None, ge=1, le=200)
    categories: list[str] | None = Field(default=None)
