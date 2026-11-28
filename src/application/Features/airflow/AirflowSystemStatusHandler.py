"""Handler for querying live Airflow system status and component health."""

from __future__ import annotations

from src.application.DTO.airflow.AirflowSystemStatusResponseDTO import (
    AirflowComponentStatusDTO,
    AirflowSystemStatusResponseDTO,
)
from src.domain.ports.airflow_orchestration_port import AirflowOrchestrationPort


class AirflowSystemStatusHandler:
    """Orchestrates query against Airflow health probes."""

    def __init__(self, airflow_port: AirflowOrchestrationPort) -> None:
        self._port = airflow_port

    def handle(self) -> AirflowSystemStatusResponseDTO:
        """Query Airflow health and return formatted DTO."""
        health = self._port.get_system_health()

        components = [
            AirflowComponentStatusDTO(
                name="Scheduler",
                status=health.scheduler_status,
                details=f"Heartbeat: {health.latest_scheduler_heartbeat or 'None'}",
            ),
            AirflowComponentStatusDTO(
                name="Database",
                status=health.database_status,
                details="Node A SQLite Metastore",
            ),
            AirflowComponentStatusDTO(
                name="Executor",
                status="Healthy" if health.is_healthy else "Degraded",
                details=f"{health.executor_type} on {health.executor_host}",
            ),
        ]

        return AirflowSystemStatusResponseDTO(
            scheduler_status=health.scheduler_status,
            database_status=health.database_status,
            executor_type=health.executor_type,
            executor_host=health.executor_host,
            latest_heartbeat=health.latest_scheduler_heartbeat,
            is_healthy=health.is_healthy,
            components=components,
        )
