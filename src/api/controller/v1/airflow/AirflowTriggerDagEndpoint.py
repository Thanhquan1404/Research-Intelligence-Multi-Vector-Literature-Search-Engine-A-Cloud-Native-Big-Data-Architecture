"""FastAPI endpoint adapter for triggering immediate Airflow DAG execution."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.airflow.AirflowTriggerDagRequestDTO import (
    AirflowTriggerDagRequestDTO,
)
from src.application.DTO.airflow.AirflowTriggerDagResponseDTO import (
    AirflowTriggerDagResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.airflow.AirflowTriggerDagHandler import (
    AirflowTriggerDagHandler,
)


def _create_default_handler() -> AirflowTriggerDagHandler:
    from src.infrastructure.adapters.airflow_rest_api_client import (
        AirflowRestApiClient,
    )

    return AirflowTriggerDagHandler(airflow_port=AirflowRestApiClient())


_handler_provider: Callable[[], AirflowTriggerDagHandler] = _create_default_handler


def set_airflow_trigger_handler_provider(
    provider: Callable[[], AirflowTriggerDagHandler]
) -> None:
    """Register dependency injection provider for AirflowTriggerDagHandler."""
    global _handler_provider
    _handler_provider = provider


def get_airflow_trigger_handler() -> AirflowTriggerDagHandler:
    """Dependency provider resolving AirflowTriggerDagHandler."""
    return _handler_provider()


router = APIRouter(prefix="/airflow", tags=["Airflow Orchestration"])


@router.post(
    "/trigger",
    response_model=ApiResponseEnvelope[AirflowTriggerDagResponseDTO],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger immediate Airflow DAG run on Node A local worker",
    description="Dispatches manual execution with dynamic batch_size and category filters.",
)
def trigger_airflow_dag_endpoint(
    request: AirflowTriggerDagRequestDTO,
    handler: AirflowTriggerDagHandler = Depends(get_airflow_trigger_handler),
) -> ApiResponseEnvelope[AirflowTriggerDagResponseDTO]:
    """Endpoint delegating execution to AirflowTriggerDagHandler."""
    try:
        data = handler.handle(request=request)
        return ApiResponseEnvelope[AirflowTriggerDagResponseDTO](
            status_code=202,
            success=True,
            message=data.message,
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(val_err),
        ) from val_err
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger Airflow DAG run: {exc}",
        ) from exc
