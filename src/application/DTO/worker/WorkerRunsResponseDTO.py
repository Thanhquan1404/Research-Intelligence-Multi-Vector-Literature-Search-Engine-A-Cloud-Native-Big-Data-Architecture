"""Response DTO for GET /api/v1/worker/runs."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerStationRecordDTO(BaseModel):
    """Per-station execution telemetry within a worker cycle."""

    station_id: str
    status: str
    duration_seconds: float | None = None
    items_processed: int | None = None
    error_message: str | None = None


class WorkerCycleReportDTO(BaseModel):
    """Single historical or active worker cycle report."""

    cycle_id: str
    trigger_source: str
    status: str
    started_at_utc: str
    finished_at_utc: str | None = None
    duration_seconds: float | None = None
    paper_limit_requested: int
    categories: list[str] = Field(default_factory=list)
    discovered_count: int = 0
    downloaded_count: int = 0
    structured_count: int = 0
    vectorized_count: int = 0
    error_message: str | None = None
    failed_stage_ids: list[str] = Field(default_factory=list)
    stations: list[WorkerStationRecordDTO] = Field(default_factory=list)


class WorkerRunsResponseDTO(BaseModel):
    """Paginated list of real worker cycle executions."""

    total_runs: int
    runs: list[WorkerCycleReportDTO] = Field(default_factory=list)
