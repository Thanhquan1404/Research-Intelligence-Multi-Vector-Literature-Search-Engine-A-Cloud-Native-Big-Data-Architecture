"""FastAPI endpoint adapter for Airflow System Status telemetry."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.airflow.AirflowSystemStatusResponseDTO import (
    AirflowSystemStatusResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.airflow.AirflowSystemStatusHandler import (
    AirflowSystemStatusHandler,
)


def _create_default_handler() -> AirflowSystemStatusHandler:
    from src.infrastructure.adapters.airflow_rest_api_client import (
        AirflowRestApiClient,
    )

    return AirflowSystemStatusHandler(airflow_port=AirflowRestApiClient())


_handler_provider: Callable[[], AirflowSystemStatusHandler] = _create_default_handler


def set_airflow_status_handler_provider(
    provider: Callable[[], AirflowSystemStatusHandler]
) -> None:
    """Register dependency injection provider for AirflowSystemStatusHandler."""
    global _handler_provider
    _handler_provider = provider


def get_airflow_status_handler() -> AirflowSystemStatusHandler:
    """Dependency provider resolving AirflowSystemStatusHandler."""
    return _handler_provider()


router = APIRouter(prefix="/airflow", tags=["Airflow Orchestration"])


@router.get(
    "/status",
    response_model=ApiResponseEnvelope[AirflowSystemStatusResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve Airflow cluster and worker status",
    description="Returns live operational health for Airflow Scheduler, Metastore, and Local Worker on Node A.",
)
def get_airflow_system_status_endpoint(
    handler: AirflowSystemStatusHandler = Depends(get_airflow_status_handler),
) -> ApiResponseEnvelope[AirflowSystemStatusResponseDTO]:
    """Endpoint delegating execution to AirflowSystemStatusHandler."""
    try:
        data = handler.handle()
        return ApiResponseEnvelope[AirflowSystemStatusResponseDTO](
            status_code=200,
            success=True,
            message="Airflow system status retrieved successfully.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve Airflow system status: {exc}",
        ) from exc
