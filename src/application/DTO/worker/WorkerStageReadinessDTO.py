"""Pydantic DTOs for 5-stage fail-closed pipeline readiness telemetry."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkerStageStatusDTO(BaseModel):
    """Dynamic connectivity status for a single pipeline stage."""

    stage_id: str
    target_host: str
    target_port: int | None = None
    status: str  # "UP" | "DOWN" | "SKIPPED"
    latency_ms: float | None = None
    error_code: str | None = None
    error_message: str | None = None
    checked_at_utc: str


class WorkerPipelineReadinessDTO(BaseModel):
    """Consolidated fail-closed pre-flight readiness across all required stages."""

    is_ready: bool
    checked_at_utc: str
    failed_stage_ids: list[str] = Field(default_factory=list)
    stages: list[WorkerStageStatusDTO] = Field(default_factory=list)
