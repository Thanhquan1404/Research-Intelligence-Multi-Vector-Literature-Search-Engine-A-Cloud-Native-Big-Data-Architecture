"""FastAPI endpoint adapter for GET /api/v1/worker/overview."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.DTO.worker.WorkerOverviewResponseDTO import (
    WorkerOverviewResponseDTO,
)
from src.application.Features.worker.WorkerOverviewHandler import WorkerOverviewHandler
from src.shared.dot_env_file_loader import load_dot_env


def _create_default_handler() -> WorkerOverviewHandler:
    from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
        JsonIngestionWorkerStateRepository,
    )

    load_dot_env()
    state_dir = os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker")
    return WorkerOverviewHandler(
        state_repository=JsonIngestionWorkerStateRepository(state_dir=state_dir)
    )


_handler_provider: Callable[[], WorkerOverviewHandler] = _create_default_handler


def set_worker_overview_handler_provider(
    provider: Callable[[], WorkerOverviewHandler]
) -> None:
    """Register DI provider for WorkerOverviewHandler."""
    global _handler_provider
    _handler_provider = provider


def get_worker_overview_handler() -> WorkerOverviewHandler:
    """Resolve WorkerOverviewHandler dependency."""
    return _handler_provider()


router = APIRouter(prefix="/worker", tags=["Data Ingestion Worker"])


@router.get(
    "/overview",
    response_model=ApiResponseEnvelope[WorkerOverviewResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve empirical ingestion worker KPIs and execution trend",
)
def get_worker_overview_endpoint(
    window: str = Query(default="24h", pattern="^(6h|24h|7d|30d)$"),
    handler: WorkerOverviewHandler = Depends(get_worker_overview_handler),
) -> ApiResponseEnvelope[WorkerOverviewResponseDTO]:
    """Thin HTTP adapter delegating to WorkerOverviewHandler."""
    try:
        data = handler.execute(time_window=window)
        return ApiResponseEnvelope[WorkerOverviewResponseDTO](
            status_code=200,
            success=True,
            message=f"Worker overview metrics retrieved for window '{window}'.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve worker overview: {exc}",
        ) from exc
