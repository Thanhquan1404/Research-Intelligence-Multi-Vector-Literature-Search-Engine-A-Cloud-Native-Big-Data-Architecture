"""Response DTO for Airflow DAG trigger outcome."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AirflowTriggerDagResponseDTO(BaseModel):
    """Result of triggering an immediate DAG run."""

    dag_id: str = Field(..., description="Target DAG ID")
    dag_run_id: str = Field(..., description="Unique generated DAG run ID")
    state: str = Field(..., description="Initial state: Queued or Running")
    execution_date: str = Field(..., description="Logical execution date ISO")
    message: str = Field(..., description="Operational status message")
