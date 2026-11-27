"""DTO for Airflow system status and component health."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AirflowComponentStatusDTO(BaseModel):
    """Status for an individual Airflow architectural component."""

    name: str = Field(..., description="Component name")
    status: str = Field(..., description="Operational status: Healthy, Running, Offline, Unknown")
    details: str | None = Field(None, description="Descriptive status note")


class AirflowSystemStatusResponseDTO(BaseModel):
    """Hierarchical payload for system status endpoint."""

    scheduler_status: str = Field(..., description="Scheduler operational status")
    database_status: str = Field(..., description="Metastore DB operational status")
    executor_type: str = Field("LocalExecutor", description="Executor mode")
    executor_host: str = Field("Node A (M3 Host)", description="Host where tasks run")
    latest_heartbeat: str | None = Field(None, description="ISO timestamp of last scheduler heartbeat")
    is_healthy: bool = Field(True, description="Overall Airflow system health flag")
    components: list[AirflowComponentStatusDTO] = Field(default_factory=list, description="Subsystem health list")
