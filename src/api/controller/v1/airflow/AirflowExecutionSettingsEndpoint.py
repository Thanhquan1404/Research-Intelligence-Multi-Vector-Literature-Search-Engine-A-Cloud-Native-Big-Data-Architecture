"""FastAPI endpoint adapter for Airflow Execution Settings."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.airflow.AirflowSettingsDTO import (
    AirflowSettingsRequestDTO,
    AirflowSettingsResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.airflow.AirflowSettingsHandler import (
    AirflowSettingsHandler,
)


def _create_default_handler() -> AirflowSettingsHandler:
    from src.infrastructure.adapters.airflow_rest_api_client import (
        AirflowRestApiClient,
    )

    return AirflowSettingsHandler(airflow_port=AirflowRestApiClient())


_handler_provider: Callable[[], AirflowSettingsHandler] = _create_default_handler


def set_airflow_settings_handler_provider(
    provider: Callable[[], AirflowSettingsHandler]
) -> None:
    """Register dependency injection provider for AirflowSettingsHandler."""
    global _handler_provider
    _handler_provider = provider


def get_airflow_settings_handler() -> AirflowSettingsHandler:
    """Dependency provider resolving AirflowSettingsHandler."""
    return _handler_provider()


router = APIRouter(prefix="/airflow", tags=["Airflow Orchestration"])


@router.get(
    "/settings",
    response_model=ApiResponseEnvelope[AirflowSettingsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve current pipeline execution settings",
    description="Returns active loop interval and paper batch size.",
)
def get_airflow_settings_endpoint(
    handler: AirflowSettingsHandler = Depends(get_airflow_settings_handler),
) -> ApiResponseEnvelope[AirflowSettingsResponseDTO]:
    """Endpoint delegating execution to AirflowSettingsHandler."""
    try:
        data = handler.get_settings()
        return ApiResponseEnvelope[AirflowSettingsResponseDTO](
            status_code=200,
            success=True,
            message="Airflow settings retrieved successfully.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve Airflow settings: {exc}",
        ) from exc


@router.put(
    "/settings",
    response_model=ApiResponseEnvelope[AirflowSettingsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Update pipeline execution settings",
    description="Updates and persists active loop interval and paper batch size.",
)
def update_airflow_settings_endpoint(
    request: AirflowSettingsRequestDTO,
    handler: AirflowSettingsHandler = Depends(get_airflow_settings_handler),
) -> ApiResponseEnvelope[AirflowSettingsResponseDTO]:
    """Endpoint delegating execution to AirflowSettingsHandler."""
    try:
        data = handler.update_settings(request)
        return ApiResponseEnvelope[AirflowSettingsResponseDTO](
            status_code=200,
            success=True,
            message="Airflow settings updated successfully.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update Airflow settings: {exc}",
        ) from exc
