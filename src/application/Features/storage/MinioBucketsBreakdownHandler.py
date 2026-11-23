"""Application feature handler for retrieving MinIO S3 Object Storage Buckets telemetry."""

from __future__ import annotations

import datetime
import os
import uuid

from src.application.DTO.storage.MinioBucketsBreakdownResponseDTO import (
    MinioBucketItemDTO,
    MinioBucketsBreakdownDataDTO,
    MinioBucketsBreakdownResponseDTO,
)
from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort


class MinioBucketsBreakdownHandler:
    """Orchestrates the retrieval of MinIO bucket storage metrics."""

    def __init__(
        self,
        minio_port: MinioStorageTelemetryPort | None = None,
        endpoint_url: str | None = None,
    ) -> None:
        self._minio_port = minio_port
        self._endpoint_url = endpoint_url or os.getenv("MINIO_ENDPOINT", "100.124.35.38:9000")

    def handle(self) -> MinioBucketsBreakdownResponseDTO:
        """Fetch bucket metrics and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-minio-{uuid.uuid4().hex[:8]}"

        if self._minio_port is not None:
            raw_buckets = self._minio_port.list_all_buckets_telemetry()
            buckets = [
                MinioBucketItemDTO(
                    name=b.get("name", ""),
                    bytes=b.get("bytes", 0),
                    object_count=b.get("object_count", 0),
                    avg_size_bytes=b.get("avg_size_bytes", 0),
                    last_ingested_at=b.get("last_ingested_at"),
                    format=b.get("format", "Standard"),
                )
                for b in raw_buckets
            ]
        else:
            buckets = []

        data = MinioBucketsBreakdownDataDTO(
            endpoint=self._endpoint_url,
            total_buckets=len(buckets),
            buckets=buckets,
        )

        return MinioBucketsBreakdownResponseDTO(
            status_code=200,
            success=True,
            message="MinIO bucket analytics retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
