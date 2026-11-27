"""DTO for Airflow pipeline execution settings."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AirflowSettingsRequestDTO(BaseModel):
    """Payload to update pipeline loop interval and batch size."""

    schedule_interval: str = Field("1h", description="Loop interval: 15m, 30m, 1h, 2h, 6h, 12h, 24h")
    batch_size: int = Field(15, ge=1, le=100, description="Paper batch size (1 to 100)")


class AirflowSettingsResponseDTO(BaseModel):
    """Payload returning current execution settings."""

    schedule_interval: str = Field(..., description="Active loop interval")
    batch_size: int = Field(..., description="Active batch size")
    next_run_display: str = Field(..., description="Estimated next run display text")
