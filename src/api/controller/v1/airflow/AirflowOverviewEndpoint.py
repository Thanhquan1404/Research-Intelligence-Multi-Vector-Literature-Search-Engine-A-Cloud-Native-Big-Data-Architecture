"""FastAPI endpoint adapter for Airflow Overview KPIs and Trends."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.DTO.airflow.AirflowOverviewResponseDTO import (
    AirflowOverviewResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.airflow.AirflowOverviewHandler import (
    AirflowOverviewHandler,
)


def _create_default_handler() -> AirflowOverviewHandler:
    from src.infrastructure.adapters.airflow_rest_api_client import (
        AirflowRestApiClient,
    )

    return AirflowOverviewHandler(airflow_port=AirflowRestApiClient())


_handler_provider: Callable[[], AirflowOverviewHandler] = _create_default_handler


def set_airflow_overview_handler_provider(
    provider: Callable[[], AirflowOverviewHandler]
) -> None:
    """Register dependency injection provider for AirflowOverviewHandler."""
    global _handler_provider
    _handler_provider = provider


def get_airflow_overview_handler() -> AirflowOverviewHandler:
    """Dependency provider resolving AirflowOverviewHandler."""
    return _handler_provider()


router = APIRouter(prefix="/airflow", tags=["Airflow Orchestration"])


@router.get(
    "/overview",
    response_model=ApiResponseEnvelope[AirflowOverviewResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve Airflow Overview KPIs and execution trends",
    description="Returns aggregate dynamic KPIs and trend time-series for 6h, 24h, 7d, or 30d window.",
)
def get_airflow_overview_endpoint(
    window: str = Query("24h", pattern="^(6h|24h|7d|30d)$", description="Temporal analysis window"),
    handler: AirflowOverviewHandler = Depends(get_airflow_overview_handler),
) -> ApiResponseEnvelope[AirflowOverviewResponseDTO]:
    """Endpoint delegating execution to AirflowOverviewHandler."""
    try:
        data = handler.handle(window=window)
        return ApiResponseEnvelope[AirflowOverviewResponseDTO](
            status_code=200,
            success=True,
            message="Airflow overview telemetry retrieved successfully.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve Airflow overview: {exc}",
        ) from exc
