"""Handler for GET /api/v1/worker/runs returning real persisted cycle executions."""

from __future__ import annotations

from src.application.DTO.worker.WorkerRunsResponseDTO import (
    WorkerCycleReportDTO,
    WorkerRunsResponseDTO,
    WorkerStationRecordDTO,
)
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)


class WorkerRunsHandler:
    """Returns real historical worker cycles without synthetic fallback entries."""

    def __init__(self, state_repository: IngestionWorkerStateRepositoryPort) -> None:
        self._repo = state_repository

    def execute(self, limit: int = 15) -> WorkerRunsResponseDTO:
        """Load up to `limit` most recent real cycle reports."""
        bounded_limit = max(1, min(100, limit))
        cycles = self._repo.list_recent_cycles(limit=bounded_limit)
        dtos = [
            WorkerCycleReportDTO(
                cycle_id=c.cycle_id,
                trigger_source=c.trigger_source,
                status=c.status,
                started_at_utc=c.started_at_utc,
                finished_at_utc=c.finished_at_utc,
                duration_seconds=c.duration_seconds,
                paper_limit_requested=c.paper_limit_requested,
                categories=list(c.categories),
                discovered_count=c.discovered_count,
                downloaded_count=c.downloaded_count,
                structured_count=c.structured_count,
                vectorized_count=c.vectorized_count,
                error_message=c.error_message,
                failed_stage_ids=list(c.failed_stage_ids),
                stations=[
                    WorkerStationRecordDTO(
                        station_id=st.station_id,
                        status=st.status,
                        duration_seconds=st.duration_seconds,
                        items_processed=st.items_processed,
                        error_message=st.error_message,
                    )
                    for st in c.stations
                ],
            )
            for c in cycles
        ]
        return WorkerRunsResponseDTO(total_runs=len(dtos), runs=dtos)
