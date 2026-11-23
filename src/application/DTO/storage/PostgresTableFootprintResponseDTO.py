"""DTO schemas for the PostgreSQL 17 Table Disk Footprint endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class PostgresTableItemDTO(BaseModel):
    """Detailed footprint metrics for an individual PostgreSQL table relation."""

    table_name: str = Field(description="Relation table name")
    row_count: int = Field(description="Live tuple estimate or exact count")
    data_bytes: int = Field(description="Pure table data size in bytes")
    index_bytes: int = Field(description="Associated index size in bytes")
    total_bytes: int = Field(description="Total relation footprint (data + index + toast)")
    notes: str = Field(default="", description="Domain explanation or semantic role")


class PostgresTableFootprintDataDTO(BaseModel):
    """Payload containing the table footprint breakdown for PostgreSQL."""

    database: str = Field(description="Database name")
    pgbouncer_endpoint: str = Field(description="PgBouncer pooled connection endpoint")
    tables: list[PostgresTableItemDTO] = Field(default_factory=list, description="List of PostgreSQL relation footprints")


class PostgresTableFootprintResponseDTO(ApiResponseEnvelope[PostgresTableFootprintDataDTO]):
    """Complete response envelope for GET /api/v1/storage/postgres-tables."""

    pass
