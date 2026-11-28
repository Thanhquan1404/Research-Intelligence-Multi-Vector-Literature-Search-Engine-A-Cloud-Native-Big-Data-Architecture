"""Response DTO for GET/PUT /api/v1/worker/settings."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerSettingsResponseDTO(BaseModel):
    """Persisted runtime settings for the standalone ingestion worker."""

    loop_interval_seconds: int
    paper_limit: int
    categories: list[str] = Field(default_factory=list)
    force_download: bool
    run_vectorization: bool
    updated_at_utc: str
    config_source: str  # "env" | "runtime_override"
