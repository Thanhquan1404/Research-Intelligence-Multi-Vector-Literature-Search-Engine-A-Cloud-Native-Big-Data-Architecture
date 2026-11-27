"""FastAPI endpoint adapter for GET/PUT /api/v1/worker/settings and POST /reset."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.DTO.worker.WorkerSettingsRequestDTO import (
    WorkerSettingsRequestDTO,
)
from src.application.DTO.worker.WorkerSettingsResponseDTO import (
    WorkerSettingsResponseDTO,
)
from src.application.Features.worker.WorkerSettingsHandler import (
    WorkerSettingsHandler,
    WorkerSettingsValidationError,
)
from src.domain.entities.ingestion_worker_state import IngestionWorkerSettings
from src.shared.dot_env_file_loader import load_dot_env


def _env_default_settings() -> IngestionWorkerSettings:
    load_dot_env()
    raw_cats = os.getenv("INGESTION_WORKER_CATEGORIES", "cs.AI,cs.LG,cs.CL")
    categories = [c.strip() for c in raw_cats.split(",") if c.strip()] or [
        "cs.AI",
        "cs.LG",
        "cs.CL",
    ]
    return IngestionWorkerSettings(
        loop_interval_seconds=max(
            60, int(os.getenv("INGESTION_WORKER_LOOP_INTERVAL_SECONDS", "3600"))
        ),
        paper_limit=max(
            1, min(200, int(os.getenv("INGESTION_WORKER_PAPER_LIMIT", "25")))
        ),
        categories=categories,
        force_download=os.getenv("INGESTION_WORKER_FORCE_DOWNLOAD", "false").lower()
        in ("true", "1", "yes"),
        run_vectorization=os.getenv("INGESTION_WORKER_RUN_VECTORIZATION", "true").lower()
        in ("true", "1", "yes"),
        config_source="env",
    )


def _create_default_handler() -> WorkerSettingsHandler:
    from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
        JsonIngestionWorkerStateRepository,
    )

    load_dot_env()
    state_dir = os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker")
    return WorkerSettingsHandler(
        state_repository=JsonIngestionWorkerStateRepository(state_dir=state_dir),
        env_defaults=_env_default_settings(),
    )


_handler_provider: Callable[[], WorkerSettingsHandler] = _create_default_handler


def set_worker_settings_handler_provider(
    provider: Callable[[], WorkerSettingsHandler]
) -> None:
    """Register DI provider for WorkerSettingsHandler."""
    global _handler_provider
    _handler_provider = provider


def get_worker_settings_handler() -> WorkerSettingsHandler:
    """Resolve WorkerSettingsHandler dependency."""
    return _handler_provider()


router = APIRouter(prefix="/worker", tags=["Data Ingestion Worker"])


@router.get(
    "/settings",
    response_model=ApiResponseEnvelope[WorkerSettingsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve persisted data ingestion worker settings",
)
def get_worker_settings_endpoint(
    handler: WorkerSettingsHandler = Depends(get_worker_settings_handler),
) -> ApiResponseEnvelope[WorkerSettingsResponseDTO]:
    try:
        data = handler.get_settings()
        return ApiResponseEnvelope[WorkerSettingsResponseDTO](
            status_code=200,
            success=True,
            message="Worker execution settings retrieved.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve worker settings: {exc}",
        ) from exc


@router.put(
    "/settings",
    response_model=ApiResponseEnvelope[WorkerSettingsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Update persisted data ingestion worker settings",
)
def update_worker_settings_endpoint(
    request: WorkerSettingsRequestDTO,
    handler: WorkerSettingsHandler = Depends(get_worker_settings_handler),
) -> ApiResponseEnvelope[WorkerSettingsResponseDTO]:
    try:
        data = handler.update_settings(request)
        return ApiResponseEnvelope[WorkerSettingsResponseDTO](
            status_code=200,
            success=True,
            message="Worker execution settings updated and persisted to data/worker/worker_settings.json.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except WorkerSettingsValidationError as val_exc:
        raise HTTPException(
            status_code=422,
            detail=val_exc.errors,
        ) from val_exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update worker settings: {exc}",
        ) from exc


@router.post(
    "/settings/reset",
    response_model=ApiResponseEnvelope[WorkerSettingsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Reset worker_settings.json back to initial .env configuration",
)
def reset_worker_settings_endpoint(
    handler: WorkerSettingsHandler = Depends(get_worker_settings_handler),
) -> ApiResponseEnvelope[WorkerSettingsResponseDTO]:
    try:
        data = handler.reset_to_env_defaults()
        return ApiResponseEnvelope[WorkerSettingsResponseDTO](
            status_code=200,
            success=True,
            message="Worker execution settings reset to initial .env defaults.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"wrk-{uuid.uuid4().hex[:8]}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset worker settings: {exc}",
        ) from exc
