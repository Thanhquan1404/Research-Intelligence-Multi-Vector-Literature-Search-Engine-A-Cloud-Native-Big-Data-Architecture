"""Response DTO for GET /api/v1/worker/overview."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerKpiAggregatesDTO(BaseModel):
    """Strict empirical KPI aggregates computed from real cycle history (null when empty)."""

    total_cycles: int = 0
    success_cycles: int = 0
    failed_cycles: int = 0
    blocked_cycles: int = 0
    success_rate_pct: float | None = None
    avg_duration_seconds: float | None = None
    total_papers_discovered: int = 0
    total_papers_downloaded: int = 0
    total_papers_structured: int = 0
    total_papers_vectorized: int = 0


class WorkerTrendPointDTO(BaseModel):
    """Time-bucketed execution outcome counts."""

    timestamp_utc: str
    success: int = 0
    failed: int = 0
    blocked: int = 0


class WorkerOverviewResponseDTO(BaseModel):
    """Windowed overview metrics strictly derived from persisted cycle history."""

    time_window: str
    kpis: WorkerKpiAggregatesDTO
    trend: list[WorkerTrendPointDTO] = Field(default_factory=list)
