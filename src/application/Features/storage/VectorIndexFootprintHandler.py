"""Application feature handler for retrieving Memory-Mapped Vector & FTS Indexes telemetry."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.storage.VectorIndexFootprintResponseDTO import (
    VectorIndexFootprintDataDTO,
    VectorIndexFootprintResponseDTO,
    VectorIndexItemDTO,
)
from src.domain.ports.postgres_storage_telemetry_port import (
    PostgresStorageTelemetryPort,
)


class VectorIndexFootprintHandler:
    """Orchestrates the retrieval of vector (HNSW) and text (GIN) index footprints."""

    def __init__(
        self,
        postgres_port: PostgresStorageTelemetryPort | None = None,
    ) -> None:
        self._postgres_port = postgres_port

    def handle(self) -> VectorIndexFootprintResponseDTO:
        """Fetch index metrics and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-idx-{uuid.uuid4().hex[:8]}"

        if self._postgres_port is not None:
            raw_indexes = self._postgres_port.get_vector_index_footprints()
            indexes = [
                VectorIndexItemDTO(
                    index_name=i.get("index_name", ""),
                    table_name=i.get("table_name", ""),
                    index_type=i.get("index_type", "UNKNOWN"),
                    size_bytes=i.get("size_bytes", 0),
                )
                for i in raw_indexes
            ]
        else:
            indexes = []

        total_bytes = sum(i.size_bytes for i in indexes)

        data = VectorIndexFootprintDataDTO(
            total_indexes=len(indexes),
            total_index_bytes=total_bytes,
            indexes=indexes,
        )

        return VectorIndexFootprintResponseDTO(
            status_code=200,
            success=True,
            message="Vector and full-text index footprints retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
