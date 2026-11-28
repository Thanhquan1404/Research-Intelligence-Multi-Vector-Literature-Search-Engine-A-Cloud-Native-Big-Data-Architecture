"""Application feature handler for retrieving PostgreSQL 17 Table Disk Footprint telemetry."""

from __future__ import annotations

import datetime
import os
import uuid

from src.application.DTO.storage.PostgresTableFootprintResponseDTO import (
    PostgresTableFootprintDataDTO,
    PostgresTableFootprintResponseDTO,
    PostgresTableItemDTO,
)
from src.domain.ports.postgres_storage_telemetry_port import (
    PostgresStorageTelemetryPort,
)


class PostgresTableFootprintHandler:
    """Orchestrates the retrieval of PostgreSQL relation table footprints."""

    def __init__(
        self,
        postgres_port: PostgresStorageTelemetryPort | None = None,
        dbname: str | None = None,
        pgbouncer_endpoint: str | None = None,
    ) -> None:
        self._postgres_port = postgres_port
        self._dbname = dbname or os.getenv("PGVECTOR_DB", "arxiv_vectors")
        pg_host = os.getenv("PGBOUNCER_HOST", "100.124.35.38")
        pg_port = os.getenv("PGBOUNCER_PORT", "6432")
        self._pgbouncer_endpoint = pgbouncer_endpoint or f"{pg_host}:{pg_port}"

    def handle(self) -> PostgresTableFootprintResponseDTO:
        """Fetch PostgreSQL table footprints and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-pg-{uuid.uuid4().hex[:8]}"

        if self._postgres_port is not None:
            raw_tables = self._postgres_port.get_table_footprints()
            tables = [
                PostgresTableItemDTO(
                    table_name=t.get("table_name", ""),
                    row_count=t.get("row_count", 0),
                    data_bytes=t.get("data_bytes", 0),
                    index_bytes=t.get("index_bytes", 0),
                    total_bytes=t.get("total_bytes", 0),
                    notes=t.get("notes", ""),
                )
                for t in raw_tables
            ]
        else:
            tables = []

        data = PostgresTableFootprintDataDTO(
            database=self._dbname,
            pgbouncer_endpoint=self._pgbouncer_endpoint,
            tables=tables,
        )

        return PostgresTableFootprintResponseDTO(
            status_code=200,
            success=True,
            message="PostgreSQL table footprints retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
