"""Domain port interface for querying PostgreSQL table and vector index storage telemetry."""

from __future__ import annotations

from typing import Any, Protocol


class PostgresStorageTelemetryPort(Protocol):
    """Protocol for querying PostgreSQL relation footprints and vector indexes."""

    def get_table_footprints(self) -> list[dict[str, Any]]:
        """Fetch live row counts, data bytes, index bytes, and total footprint per table."""
        ...

    def get_vector_index_footprints(self) -> list[dict[str, Any]]:
        """Fetch index names, base tables, index types (HNSW/GIN), and disk size bytes."""
        ...

    def get_pgvector_domain_summary(self) -> dict[str, Any]:
        """Fetch aggregated metrics for embeddings rows, chunks rows, and index bytes."""
        ...
