"""Response DTO for POST /api/v1/worker/trigger, /pause, /resume."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.application.DTO.worker.WorkerStageReadinessDTO import WorkerStageStatusDTO


class WorkerTriggerResponseDTO(BaseModel):
    """Structured acceptance or fail-closed rejection payload for worker commands."""

    accepted: bool
    command_id: str | None = None
    action: str
    worker_online: bool
    rejection_code: str | None = None  # "PIPELINE_DEPENDENCY_OFFLINE" | "WORKER_PROCESS_OFFLINE" | "WORKER_BUSY"
    failed_stages: list[WorkerStageStatusDTO] = Field(default_factory=list)
