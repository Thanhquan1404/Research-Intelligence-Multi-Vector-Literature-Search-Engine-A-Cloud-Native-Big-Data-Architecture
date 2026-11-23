"""Domain port interface for querying MinIO S3 object lake storage telemetry."""

from __future__ import annotations

from typing import Any, Protocol


class MinioStorageTelemetryPort(Protocol):
    """Protocol for querying MinIO bucket and lake storage metrics."""

    def get_bucket_telemetry(self, bucket_name: str) -> dict[str, Any]:
        """Fetch byte count, object count, and last ingested timestamp for a bucket."""
        ...

    def list_all_buckets_telemetry(self) -> list[dict[str, Any]]:
        """Fetch telemetry for all available buckets."""
        ...
