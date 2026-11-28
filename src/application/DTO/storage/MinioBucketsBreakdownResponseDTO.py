"""DTO schemas for the MinIO S3 Object Storage Buckets endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class MinioBucketItemDTO(BaseModel):
    """Detailed telemetry record for an individual MinIO bucket."""

    name: str = Field(description="MinIO bucket name")
    bytes: int = Field(description="Total stored bytes in bucket")
    object_count: int = Field(description="Object count in bucket")
    avg_size_bytes: int = Field(description="Average size per object in bytes")
    last_ingested_at: str | None = Field(default=None, description="ISO-8601 timestamp of latest modification")
    format: str = Field(default="Standard", description="Storage format or compression tag")


class MinioBucketsBreakdownDataDTO(BaseModel):
    """Payload containing the list of monitored MinIO S3 buckets."""

    endpoint: str = Field(description="MinIO S3 server endpoint address")
    total_buckets: int = Field(description="Total count of monitored buckets")
    buckets: list[MinioBucketItemDTO] = Field(default_factory=list, description="Detailed list of bucket metrics")


class MinioBucketsBreakdownResponseDTO(ApiResponseEnvelope[MinioBucketsBreakdownDataDTO]):
    """Complete response envelope for GET /api/v1/storage/minio-buckets."""

    pass
