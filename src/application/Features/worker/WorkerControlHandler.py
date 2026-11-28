"""Handler for POST /api/v1/worker/trigger, /pause, and /resume with fail-closed gating."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from src.application.DTO.worker.WorkerStageReadinessDTO import WorkerStageStatusDTO
from src.application.DTO.worker.WorkerTriggerRequestDTO import WorkerTriggerRequestDTO
from src.application.DTO.worker.WorkerTriggerResponseDTO import WorkerTriggerResponseDTO
from src.domain.entities.ingestion_worker_state import WorkerControlCommand
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class WorkerControlHandler:
    """Enforces fail-closed 5-stage readiness & worker liveness before enqueueing commands."""

    def __init__(
        self,
        state_repository: IngestionWorkerStateRepositoryPort,
        readiness_prober: PipelineStageReadinessProberPort,
    ) -> None:
        self._repo = state_repository
        self._prober = readiness_prober

    def trigger_cycle(
        self, request: WorkerTriggerRequestDTO | None = None
    ) -> tuple[int, bool, str, WorkerTriggerResponseDTO]:
        """Validate 5-stage readiness and worker process liveness before triggering a run."""
        runtime = self._repo.load_runtime_state()
        readiness = self._prober.probe_all_stages()

        failed_stage_dtos = [
            WorkerStageStatusDTO(
                stage_id=s.stage_id,
                target_host=s.target_host,
                target_port=s.target_port,
                status=s.status,
                latency_ms=s.latency_ms,
                error_code=s.error_code,
                error_message=s.error_message,
                checked_at_utc=s.checked_at_utc,
            )
            for s in readiness.stages
            if s.status == "DOWN"
        ]

        # Fail-closed check 1: Any required pipeline stage offline (including SPECTER2)
        if not readiness.is_ready:
            failed_names = ", ".join(readiness.failed_stage_ids)
            return (
                503,
                False,
                f"Pipeline trigger rejected: required stage(s) unavailable [{failed_names}].",
                WorkerTriggerResponseDTO(
                    accepted=False,
                    command_id=None,
                    action="trigger",
                    worker_online=runtime.worker_online,
                    rejection_code="PIPELINE_DEPENDENCY_OFFLINE",
                    failed_stages=failed_stage_dtos,
                ),
            )

        # Fail-closed check 2: Standalone worker process offline
        if not runtime.worker_online:
            return (
                503,
                False,
                "Pipeline trigger rejected: standalone worker process is offline (run `python scripts/run_worker.py`).",
                WorkerTriggerResponseDTO(
                    accepted=False,
                    command_id=None,
                    action="trigger",
                    worker_online=False,
                    rejection_code="WORKER_PROCESS_OFFLINE",
                    failed_stages=[],
                ),
            )

        # Single-flight check: Refuse overlapping cycles
        if runtime.lifecycle_status == "RUNNING":
            return (
                409,
                False,
                f"Pipeline trigger rejected: worker is already running cycle '{runtime.active_cycle_id}'.",
                WorkerTriggerResponseDTO(
                    accepted=False,
                    command_id=None,
                    action="trigger",
                    worker_online=True,
                    rejection_code="WORKER_BUSY",
                    failed_stages=[],
                ),
            )

        cmd_id = f"cmd-{uuid.uuid4().hex[:10]}"
        payload = {}
        if request is not None:
            if request.paper_limit is not None:
                payload["paper_limit"] = request.paper_limit
            if request.categories is not None:
                payload["categories"] = [c.strip() for c in request.categories if c.strip()]

        self._repo.enqueue_command(
            WorkerControlCommand(
                command_id=cmd_id,
                action="trigger",
                created_at_utc=_utc_now_iso(),
                payload=payload,
            )
        )
        return (
            202,
            True,
            f"Immediate ingestion cycle queued for standalone worker (command_id={cmd_id}).",
            WorkerTriggerResponseDTO(
                accepted=True,
                command_id=cmd_id,
                action="trigger",
                worker_online=True,
                rejection_code=None,
                failed_stages=[],
            ),
        )

    def pause_worker(self) -> tuple[int, bool, str, WorkerTriggerResponseDTO]:
        """Enqueue a pause command for the standalone worker."""
        runtime = self._repo.load_runtime_state()
        if not runtime.worker_online:
            return (
                503,
                False,
                "Cannot pause: standalone worker process is offline.",
                WorkerTriggerResponseDTO(
                    accepted=False,
                    command_id=None,
                    action="pause",
                    worker_online=False,
                    rejection_code="WORKER_PROCESS_OFFLINE",
                ),
            )
        cmd_id = f"cmd-{uuid.uuid4().hex[:10]}"
        self._repo.enqueue_command(
            WorkerControlCommand(
                command_id=cmd_id,
                action="pause",
                created_at_utc=_utc_now_iso(),
            )
        )
        return (
            202,
            True,
            f"Pause command queued (command_id={cmd_id}).",
            WorkerTriggerResponseDTO(
                accepted=True,
                command_id=cmd_id,
                action="pause",
                worker_online=True,
            ),
        )

    def resume_worker(self) -> tuple[int, bool, str, WorkerTriggerResponseDTO]:
        """Enqueue a resume command for the standalone worker."""
        runtime = self._repo.load_runtime_state()
        if not runtime.worker_online:
            return (
                503,
                False,
                "Cannot resume: standalone worker process is offline.",
                WorkerTriggerResponseDTO(
                    accepted=False,
                    command_id=None,
                    action="resume",
                    worker_online=False,
                    rejection_code="WORKER_PROCESS_OFFLINE",
                ),
            )
        cmd_id = f"cmd-{uuid.uuid4().hex[:10]}"
        self._repo.enqueue_command(
            WorkerControlCommand(
                command_id=cmd_id,
                action="resume",
                created_at_utc=_utc_now_iso(),
            )
        )
        return (
            202,
            True,
            f"Resume command queued (command_id={cmd_id}).",
            WorkerTriggerResponseDTO(
                accepted=True,
                command_id=cmd_id,
                action="resume",
                worker_online=True,
            ),
        )
