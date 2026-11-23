"""DTO schemas for the Memory-Mapped Vector & FTS Indexes endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class VectorIndexItemDTO(BaseModel):
    """Metrics for an individual PostgreSQL vector or full-text search index."""

    index_name: str = Field(description="PostgreSQL index relation name")
    table_name: str = Field(description="Associated base table name")
    index_type: str = Field(description="Access method (HNSW_COSINE, GIN_FTS, BTREE)")
    size_bytes: int = Field(description="Disk footprint of index in bytes")
    in_memory: bool = Field(default=True, description="Indicates whether index fits within allocated RAM buffers")


class VectorIndexFootprintDataDTO(BaseModel):
    """Payload containing vector and full-text index footprint metrics."""

    total_indexes: int = Field(description="Count of monitored vector and full-text indexes")
    total_index_bytes: int = Field(description="Aggregated disk bytes across all indexes")
    indexes: list[VectorIndexItemDTO] = Field(default_factory=list, description="List of individual index footprints")


class VectorIndexFootprintResponseDTO(ApiResponseEnvelope[VectorIndexFootprintDataDTO]):
    """Complete response envelope for GET /api/v1/storage/vector-indexes."""

    pass
