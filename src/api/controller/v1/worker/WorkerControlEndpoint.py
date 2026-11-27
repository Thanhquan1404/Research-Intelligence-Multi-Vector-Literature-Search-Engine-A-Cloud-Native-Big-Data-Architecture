"""FastAPI endpoint adapter for POST /api/v1/worker/trigger, /pause, and /resume."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Body, Depends
from fastapi.responses import JSONResponse

from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.DTO.worker.WorkerTriggerRequestDTO import WorkerTriggerRequestDTO
from src.application.DTO.worker.WorkerTriggerResponseDTO import WorkerTriggerResponseDTO
from src.application.Features.worker.WorkerControlHandler import WorkerControlHandler
from src.shared.dot_env_file_loader import load_dot_env


def _create_default_handler() -> WorkerControlHandler:
    from src.infrastructure.adapters.pipeline_stage_readiness_prober_adapter import (
        PipelineStageReadinessProberAdapter,
    )
    from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
        JsonIngestionWorkerStateRepository,
    )

    load_dot_env()
    state_dir = os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker")
    stale_secs = float(os.getenv("INGESTION_WORKER_HEARTBEAT_STALE_SECONDS", "15.0"))
    return WorkerControlHandler(
        state_repository=JsonIngestionWorkerStateRepository(
            state_dir=state_dir,
            heartbeat_stale_threshold_seconds=stale_secs,
        ),
        readiness_prober=PipelineStageReadinessProberAdapter(),
    )


_handler_provider: Callable[[], WorkerControlHandler] = _create_default_handler


def set_worker_control_handler_provider(
    provider: Callable[[], WorkerControlHandler]
) -> None:
    """Register DI provider for WorkerControlHandler."""
    global _handler_provider
    _handler_provider = provider


def get_worker_control_handler() -> WorkerControlHandler:
    """Resolve WorkerControlHandler dependency."""
    return _handler_provider()


router = APIRouter(prefix="/worker", tags=["Data Ingestion Worker"])


def _envelope_json_response(
    http_code: int,
    success: bool,
    message: str,
    data: WorkerTriggerResponseDTO,
) -> JSONResponse:
    envelope = ApiResponseEnvelope[WorkerTriggerResponseDTO](
        status_code=http_code,
        success=success,
        message=message,
        data=data,
        timestamp=datetime.now(timezone.utc).isoformat(),
        correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
    )
    return JSONResponse(status_code=http_code, content=envelope.model_dump())


@router.post(
    "/trigger",
    response_model=ApiResponseEnvelope[WorkerTriggerResponseDTO],
    summary="Trigger an immediate ingestion cycle (fail-closed HTTP 503 if any stage is down)",
)
def trigger_worker_cycle_endpoint(
    request: WorkerTriggerRequestDTO | None = Body(default=None),
    handler: WorkerControlHandler = Depends(get_worker_control_handler),
) -> JSONResponse:
    """Enforces 5-stage readiness & worker liveness; returns HTTP 503 on contract failure."""
    code, ok, message, data = handler.trigger_cycle(request)
    return _envelope_json_response(code, ok, message, data)


@router.post(
    "/pause",
    response_model=ApiResponseEnvelope[WorkerTriggerResponseDTO],
    summary="Pause scheduled cycles on the standalone ingestion worker",
)
def pause_worker_endpoint(
    handler: WorkerControlHandler = Depends(get_worker_control_handler),
) -> JSONResponse:
    code, ok, message, data = handler.pause_worker()
    return _envelope_json_response(code, ok, message, data)


@router.post(
    "/resume",
    response_model=ApiResponseEnvelope[WorkerTriggerResponseDTO],
    summary="Resume scheduled cycles on the standalone ingestion worker",
)
def resume_worker_endpoint(
    handler: WorkerControlHandler = Depends(get_worker_control_handler),
) -> JSONResponse:
    code, ok, message, data = handler.resume_worker()
    return _envelope_json_response(code, ok, message, data)
