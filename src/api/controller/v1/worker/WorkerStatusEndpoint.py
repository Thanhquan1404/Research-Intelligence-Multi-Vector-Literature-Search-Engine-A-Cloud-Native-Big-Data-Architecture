"""FastAPI endpoint adapter for GET /api/v1/worker/status."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.DTO.worker.WorkerStatusResponseDTO import WorkerStatusResponseDTO
from src.application.Features.worker.WorkerStatusHandler import WorkerStatusHandler
from src.shared.dot_env_file_loader import load_dot_env


def _create_default_handler() -> WorkerStatusHandler:
    from src.infrastructure.adapters.pipeline_stage_readiness_prober_adapter import (
        PipelineStageReadinessProberAdapter,
    )
    from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
        JsonIngestionWorkerStateRepository,
    )

    load_dot_env()
    state_dir = os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker")
    stale_secs = float(os.getenv("INGESTION_WORKER_HEARTBEAT_STALE_SECONDS", "15.0"))
    return WorkerStatusHandler(
        state_repository=JsonIngestionWorkerStateRepository(
            state_dir=state_dir,
            heartbeat_stale_threshold_seconds=stale_secs,
        ),
        readiness_prober=PipelineStageReadinessProberAdapter(),
    )


_handler_provider: Callable[[], WorkerStatusHandler] = _create_default_handler


def set_worker_status_handler_provider(provider: Callable[[], WorkerStatusHandler]) -> None:
    """Register DI provider for WorkerStatusHandler."""
    global _handler_provider
    _handler_provider = provider


def get_worker_status_handler() -> WorkerStatusHandler:
    """Resolve WorkerStatusHandler dependency."""
    return _handler_provider()


router = APIRouter(prefix="/worker", tags=["Data Ingestion Worker"])


@router.get(
    "/status",
    response_model=ApiResponseEnvelope[WorkerStatusResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve live standalone worker status and 5-stage pipeline readiness",
)
def get_worker_status_endpoint(
    handler: WorkerStatusHandler = Depends(get_worker_status_handler),
) -> ApiResponseEnvelope[WorkerStatusResponseDTO]:
    """Thin HTTP adapter delegating to WorkerStatusHandler."""
    try:
        data = handler.execute()
        return ApiResponseEnvelope[WorkerStatusResponseDTO](
            status_code=200,
            success=True,
            message="Worker runtime status and 5-stage readiness retrieved.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve worker status: {exc}",
        ) from exc
