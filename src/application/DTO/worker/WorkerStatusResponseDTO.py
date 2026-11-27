"""Response DTO for GET /api/v1/worker/status."""

from __future__ import annotations

from pydantic import BaseModel

from src.application.DTO.worker.WorkerStageReadinessDTO import (
    WorkerPipelineReadinessDTO,
)


class WorkerRuntimeStatusDTO(BaseModel):
    """Dynamic runtime heartbeat and lifecycle snapshot of scripts/run_worker.py."""

    worker_online: bool
    pid: int | None = None
    lifecycle_status: str  # "IDLE" | "RUNNING" | "PAUSED" | "BLOCKED" | "OFFLINE" | "ERROR"
    active_cycle_id: str | None = None
    started_at_utc: str | None = None
    heartbeat_at_utc: str | None = None
    last_run_at_utc: str | None = None
    next_scheduled_run_at_utc: str | None = None
    total_cycles_completed: int = 0
    consecutive_failures: int = 0
    blocked_reason: str | None = None


class WorkerStatusResponseDTO(BaseModel):
    """Combined worker process status and live 5-stage pipeline readiness."""

    runtime: WorkerRuntimeStatusDTO
    readiness: WorkerPipelineReadinessDTO
    can_trigger: bool
    trigger_block_reason: str | None = None
