"""Domain entities for Apache Airflow orchestration, runs, and tasks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AirflowSystemHealth:
    """Live health status of Airflow subsystems on Node A."""

    scheduler_status: str
    database_status: str
    latest_scheduler_heartbeat: str | None
    executor_type: str = "LocalExecutor"
    executor_host: str = "Node A (M3 Host)"
    is_healthy: bool = True


@dataclass(frozen=True)
class AirflowTaskInstanceDetail:
    """Individual task instance within a DAG run."""

    task_id: str
    state: str
    duration_seconds: float | None
    start_date: str | None
    end_date: str | None
    operator: str
    try_number: int = 1


@dataclass(frozen=True)
class AirflowDagRunDetail:
    """Execution detail of a DAG run."""

    dag_run_id: str
    dag_id: str
    state: str
    execution_date: str
    start_date: str | None
    end_date: str | None
    duration_seconds: float | None
    run_type: str
    conf: dict[str, Any] = field(default_factory=dict)
    task_instances: list[AirflowTaskInstanceDetail] = field(default_factory=list)


@dataclass(frozen=True)
class AirflowTriggerResult:
    """Outcome of triggering an Airflow DAG run."""

    dag_id: str
    dag_run_id: str
    state: str
    execution_date: str
    message: str


@dataclass(frozen=True)
class AirflowExecutionSettings:
    """Operational settings for pipeline loop execution."""

    schedule_interval: str  # e.g., '1h', '6h', '12h', '24h'
    batch_size: int          # Papers to fetch per execution run (5–100)
    next_run_display: str    # Human-readable next run string
