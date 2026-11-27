"""FastAPI endpoint adapter for GET /api/v1/worker/runs."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.DTO.worker.WorkerRunsResponseDTO import WorkerRunsResponseDTO
from src.application.Features.worker.WorkerRunsHandler import WorkerRunsHandler
from src.shared.dot_env_file_loader import load_dot_env


def _create_default_handler() -> WorkerRunsHandler:
    from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
        JsonIngestionWorkerStateRepository,
    )

    load_dot_env()
    state_dir = os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker")
    return WorkerRunsHandler(
        state_repository=JsonIngestionWorkerStateRepository(state_dir=state_dir)
    )


_handler_provider: Callable[[], WorkerRunsHandler] = _create_default_handler


def set_worker_runs_handler_provider(provider: Callable[[], WorkerRunsHandler]) -> None:
    """Register DI provider for WorkerRunsHandler."""
    global _handler_provider
    _handler_provider = provider


def get_worker_runs_handler() -> WorkerRunsHandler:
    """Resolve WorkerRunsHandler dependency."""
    return _handler_provider()


router = APIRouter(prefix="/worker", tags=["Data Ingestion Worker"])


@router.get(
    "/runs",
    response_model=ApiResponseEnvelope[WorkerRunsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve recent standalone ingestion worker cycle runs",
)
def get_worker_runs_endpoint(
    limit: int = Query(default=15, ge=1, le=100),
    handler: WorkerRunsHandler = Depends(get_worker_runs_handler),
) -> ApiResponseEnvelope[WorkerRunsResponseDTO]:
    """Thin HTTP adapter delegating to WorkerRunsHandler."""
    try:
        data = handler.execute(limit=limit)
        return ApiResponseEnvelope[WorkerRunsResponseDTO](
            status_code=200,
            success=True,
            message=f"Retrieved {data.total_runs} recent worker cycle run(s).",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve worker runs: {exc}",
        ) from exc
