"""FastAPI endpoint adapter for Airflow DAG Runs and Station Tasks."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.DTO.airflow.AirflowDagRunsResponseDTO import (
    AirflowDagRunsResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.airflow.AirflowDagRunsHandler import (
    AirflowDagRunsHandler,
)


def _create_default_handler() -> AirflowDagRunsHandler:
    from src.infrastructure.adapters.airflow_rest_api_client import (
        AirflowRestApiClient,
    )

    return AirflowDagRunsHandler(airflow_port=AirflowRestApiClient())


_handler_provider: Callable[[], AirflowDagRunsHandler] = _create_default_handler


def set_airflow_dag_runs_handler_provider(
    provider: Callable[[], AirflowDagRunsHandler]
) -> None:
    """Register dependency injection provider for AirflowDagRunsHandler."""
    global _handler_provider
    _handler_provider = provider


def get_airflow_dag_runs_handler() -> AirflowDagRunsHandler:
    """Dependency provider resolving AirflowDagRunsHandler."""
    return _handler_provider()


router = APIRouter(prefix="/airflow", tags=["Airflow Orchestration"])


@router.get(
    "/runs",
    response_model=ApiResponseEnvelope[AirflowDagRunsResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Retrieve recent DAG runs and station task instances",
    description="Returns detailed execution history, station durations, and status for specified DAG.",
)
def get_airflow_dag_runs_endpoint(
    dag_id: str = Query("arxiv_raw_ingestion_pipeline", description="Target DAG ID"),
    limit: int = Query(15, ge=1, le=50, description="Max runs to return"),
    handler: AirflowDagRunsHandler = Depends(get_airflow_dag_runs_handler),
) -> ApiResponseEnvelope[AirflowDagRunsResponseDTO]:
    """Endpoint delegating execution to AirflowDagRunsHandler."""
    try:
        data = handler.handle(dag_id=dag_id, limit=limit)
        return ApiResponseEnvelope[AirflowDagRunsResponseDTO](
            status_code=200,
            success=True,
            message="Airflow DAG runs retrieved successfully.",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve DAG runs: {exc}",
        ) from exc
