"""Handler for listing Airflow DAG runs and task instances."""

from __future__ import annotations

from src.application.DTO.airflow.AirflowDagRunsResponseDTO import (
    AirflowDagRunDTO,
    AirflowDagRunsResponseDTO,
    AirflowTaskInstanceDTO,
)
from src.domain.ports.airflow_orchestration_port import AirflowOrchestrationPort


class AirflowDagRunsHandler:
    """Orchestrates DAG run history retrieval and station mapping."""

    def __init__(self, airflow_port: AirflowOrchestrationPort) -> None:
        self._port = airflow_port

    def handle(
        self, dag_id: str = "arxiv_raw_ingestion_pipeline", limit: int = 15
    ) -> AirflowDagRunsResponseDTO:
        """Fetch runs from port and map to response DTO."""
        runs_domain = self._port.list_dag_runs(dag_id=dag_id, limit=limit)

        mapped_runs: list[AirflowDagRunDTO] = []
        for r in runs_domain:
            mapped_tasks = [
                AirflowTaskInstanceDTO(
                    task_id=t.task_id,
                    state=t.state,
                    duration_seconds=t.duration_seconds,
                    start_date=t.start_date,
                    end_date=t.end_date,
                    operator=t.operator,
                    try_number=t.try_number,
                )
                for t in r.task_instances
            ]

            mapped_runs.append(
                AirflowDagRunDTO(
                    dag_run_id=r.dag_run_id,
                    dag_id=r.dag_id,
                    state=r.state,
                    execution_date=r.execution_date,
                    start_date=r.start_date,
                    end_date=r.end_date,
                    duration_seconds=r.duration_seconds,
                    run_type=r.run_type,
                    conf=r.conf,
                    task_instances=mapped_tasks,
                )
            )

        return AirflowDagRunsResponseDTO(
            dag_id=dag_id,
            total_runs=len(mapped_runs),
            runs=mapped_runs,
        )
