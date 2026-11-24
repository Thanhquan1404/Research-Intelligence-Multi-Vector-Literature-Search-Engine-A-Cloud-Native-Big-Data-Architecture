"""DTO schemas for the Cumulative Storage Growth History endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class StorageGrowthPointDTO(BaseModel):
    """Temporal data point representing storage consumption at a specific moment in time."""

    timestamp: str = Field(description="ISO-8601 UTC timestamp of the sample")
    raw_pdf_bytes: int = Field(description="Total bytes consumed by MinIO raw PDFs bucket")
    parquet_lake_bytes: int = Field(description="Total bytes consumed by MinIO Parquet structured lake")
    pgvector_bytes: int = Field(description="Total bytes consumed by PostgreSQL pgvector tables and indexes")
    total_bytes: int = Field(description="Combined total lakehouse storage consumption in bytes")


class StorageGrowthHistoryDataDTO(BaseModel):
    """Payload for cumulative storage growth history with downsampling and window bounds."""

    unit: str = Field(description="Requested visualization unit (6h, hours, weeks, months, years)")
    start_time: str = Field(description="ISO-8601 UTC timestamp of earliest query boundary")
    end_time: str = Field(description="ISO-8601 UTC timestamp of latest query boundary")
    total_points: int = Field(description="Count of points returned after downsampling")
    points: list[StorageGrowthPointDTO] = Field(
        default_factory=list, description="Chronologically sorted storage growth points"
    )


class StorageGrowthHistoryResponseDTO(ApiResponseEnvelope[StorageGrowthHistoryDataDTO]):
    """Standardized response envelope for storage growth history endpoint."""
    pass
