"""Port interface for interacting with Apache Airflow orchestration engine."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.domain.entities.airflow_orchestration_entity import (
    AirflowDagRunDetail,
    AirflowExecutionSettings,
    AirflowSystemHealth,
    AirflowTaskInstanceDetail,
    AirflowTriggerResult,
)


class AirflowOrchestrationPort(ABC):
    """Abstract port for querying and triggering Airflow DAGs."""

    @abstractmethod
    def get_system_health(self) -> AirflowSystemHealth:
        """Query Airflow health endpoint and return live operational status."""
        raise NotImplementedError

    @abstractmethod
    def list_dag_runs(
        self, dag_id: str = "arxiv_raw_ingestion_pipeline", limit: int = 15
    ) -> list[AirflowDagRunDetail]:
        """Fetch recent execution runs for a specified DAG."""
        raise NotImplementedError

    @abstractmethod
    def get_task_instances(
        self, dag_id: str, dag_run_id: str
    ) -> list[AirflowTaskInstanceDetail]:
        """Fetch all station task instances for a specific DAG run."""
        raise NotImplementedError

    @abstractmethod
    def trigger_dag_run(
        self, dag_id: str, conf: dict[str, Any]
    ) -> AirflowTriggerResult:
        """Trigger an immediate DAG execution run with dynamic parameter payload."""
        raise NotImplementedError

    @abstractmethod
    def get_execution_settings(self) -> AirflowExecutionSettings:
        """Retrieve dynamic pipeline execution settings."""
        raise NotImplementedError

    @abstractmethod
    def update_execution_settings(
        self, settings: AirflowExecutionSettings
    ) -> AirflowExecutionSettings:
        """Persist updated pipeline execution settings."""
        raise NotImplementedError
