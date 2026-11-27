"""Handler for GET /api/v1/worker/status combining worker liveness and 5-stage readiness."""

from __future__ import annotations

from src.application.DTO.worker.WorkerStageReadinessDTO import (
    WorkerPipelineReadinessDTO,
    WorkerStageStatusDTO,
)
from src.application.DTO.worker.WorkerStatusResponseDTO import (
    WorkerRuntimeStatusDTO,
    WorkerStatusResponseDTO,
)
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)


class WorkerStatusHandler:
    """Combines live standalone worker heartbeat with active 5-stage pipeline probes."""

    def __init__(
        self,
        state_repository: IngestionWorkerStateRepositoryPort,
        readiness_prober: PipelineStageReadinessProberPort,
    ) -> None:
        self._repo = state_repository
        self._prober = readiness_prober

    def execute(self) -> WorkerStatusResponseDTO:
        """Probe all stages and load worker runtime state with zero mock fallback."""
        runtime = self._repo.load_runtime_state()
        readiness = self._prober.probe_all_stages()

        can_trigger = True
        block_reasons: list[str] = []

        if not runtime.worker_online:
            can_trigger = False
            block_reasons.append(
                "Standalone worker process is offline (start via `python scripts/run_worker.py`)."
            )
        elif runtime.lifecycle_status == "RUNNING":
            can_trigger = False
            block_reasons.append(
                f"Worker is currently executing cycle '{runtime.active_cycle_id}'."
            )

        if not readiness.is_ready:
            can_trigger = False
            block_reasons.append(
                f"Required pipeline stage(s) unavailable: {', '.join(readiness.failed_stage_ids)}."
            )

        effective_lifecycle = runtime.lifecycle_status
        if runtime.worker_online and not readiness.is_ready and runtime.lifecycle_status != "RUNNING":
            effective_lifecycle = "BLOCKED"

        return WorkerStatusResponseDTO(
            runtime=WorkerRuntimeStatusDTO(
                worker_online=runtime.worker_online,
                pid=runtime.pid,
                lifecycle_status=effective_lifecycle,
                active_cycle_id=runtime.active_cycle_id,
                started_at_utc=runtime.started_at_utc,
                heartbeat_at_utc=runtime.heartbeat_at_utc,
                last_run_at_utc=runtime.last_run_at_utc,
                next_scheduled_run_at_utc=runtime.next_scheduled_run_at_utc,
                total_cycles_completed=runtime.total_cycles_completed,
                consecutive_failures=runtime.consecutive_failures,
                blocked_reason=" ".join(block_reasons) if block_reasons else runtime.blocked_reason,
            ),
            readiness=WorkerPipelineReadinessDTO(
                is_ready=readiness.is_ready,
                checked_at_utc=readiness.checked_at_utc,
                failed_stage_ids=list(readiness.failed_stage_ids),
                stages=[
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
                ],
            ),
            can_trigger=can_trigger,
            trigger_block_reason=" ".join(block_reasons) if block_reasons else None,
        )
