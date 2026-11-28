"""DTO for Airflow overview KPIs and execution trends."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AirflowTrendPointDTO(BaseModel):
    """Execution status counts for a single temporal slice."""

    timestamp: str = Field(..., description="Temporal label, e.g. 04:00, Nov 22")
    success: int = Field(0, description="Successful run count")
    failed: int = Field(0, description="Failed run count")
    running: int = Field(0, description="Running/queued count")


class AirflowKpisDTO(BaseModel):
    """Aggregate KPIs for selected time window."""

    active_dags: int = Field(..., description="Number of active/running DAGs")
    success_rate_pct: float = Field(..., description="Percentage of successful DAG runs")
    total_runs: int = Field(..., description="Total runs in window")
    running_tasks: int = Field(..., description="Currently running station tasks")


class AirflowOverviewResponseDTO(BaseModel):
    """Combined payload for Airflow Management Hero KPIs and trend chart."""

    time_window: str = Field(..., description="Window requested: 6h, 24h, 7d, 30d")
    kpis: AirflowKpisDTO = Field(..., description="Key performance indicators")
    trend: list[AirflowTrendPointDTO] = Field(default_factory=list, description="Trend data series")
