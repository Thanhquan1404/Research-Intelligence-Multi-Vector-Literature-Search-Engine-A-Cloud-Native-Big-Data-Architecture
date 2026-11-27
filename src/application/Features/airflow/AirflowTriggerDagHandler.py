"""Handler for triggering immediate Airflow DAG runs."""

from __future__ import annotations

from src.application.DTO.airflow.AirflowTriggerDagRequestDTO import (
    AirflowTriggerDagRequestDTO,
)
from src.application.DTO.airflow.AirflowTriggerDagResponseDTO import (
    AirflowTriggerDagResponseDTO,
)
from src.application.Features.airflow.AirflowTriggerDagValidator import (
    AirflowTriggerDagValidator,
)
from src.domain.ports.airflow_orchestration_port import AirflowOrchestrationPort


class AirflowTriggerDagHandler:
    """Orchestrates validation and trigger dispatch."""

    def __init__(self, airflow_port: AirflowOrchestrationPort) -> None:
        self._port = airflow_port
        self._validator = AirflowTriggerDagValidator()

    def handle(
        self, request: AirflowTriggerDagRequestDTO
    ) -> AirflowTriggerDagResponseDTO:
        """Validate request and trigger DAG execution."""
        self._validator.validate(request)

        conf = {
            "batch_size": request.batch_size,
            "categories": request.categories,
            "force_download": request.force_download,
        }

        result = self._port.trigger_dag_run(dag_id=request.dag_id, conf=conf)

        return AirflowTriggerDagResponseDTO(
            dag_id=result.dag_id,
            dag_run_id=result.dag_run_id,
            state=result.state,
            execution_date=result.execution_date,
            message=result.message,
        )
