"""DTO for Airflow DAG runs and task instance details."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class AirflowTaskInstanceDTO(BaseModel):
    """Execution status of an individual Station task."""

    task_id: str = Field(..., description="Task identifier, e.g. api_connectivity_health_check")
    state: str = Field(..., description="Success, Running, Failed, Upstream_Failed, Queued")
    duration_seconds: float | None = Field(None, description="Task duration in seconds")
    start_date: str | None = Field(None, description="Task start time ISO")
    end_date: str | None = Field(None, description="Task completion time ISO")
    operator: str = Field("PipelineStationOperator", description="Operator class")
    try_number: int = Field(1, description="Attempt number")


class AirflowDagRunDTO(BaseModel):
    """Hierarchical DTO for a DAG run."""

    dag_run_id: str = Field(..., description="Unique DAG run ID")
    dag_id: str = Field(..., description="DAG ID")
    state: str = Field(..., description="Success, Running, Failed, Queued")
    execution_date: str = Field(..., description="Logical execution date")
    start_date: str | None = Field(None, description="Actual start time ISO")
    end_date: str | None = Field(None, description="Completion time ISO")
    duration_seconds: float | None = Field(None, description="Total run duration in seconds")
    run_type: str = Field(..., description="scheduled or manual")
    conf: dict[str, Any] = Field(default_factory=dict, description="Configuration parameters passed")
    task_instances: list[AirflowTaskInstanceDTO] = Field(default_factory=list, description="Station tasks")


class AirflowDagRunsResponseDTO(BaseModel):
    """Container payload for DAG runs list."""

    dag_id: str = Field(..., description="DAG ID queried")
    total_runs: int = Field(..., description="Total runs retrieved")
    runs: list[AirflowDagRunDTO] = Field(default_factory=list, description="List of DAG run DTOs")
