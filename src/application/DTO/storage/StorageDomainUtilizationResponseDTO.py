"""DTO schemas for the Storage Domain Quota Utilization endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class RawPdfBucketSummaryDTO(BaseModel):
    """Telemetry metrics for the MinIO raw PDF blob bucket."""

    bytes: int = Field(description="Total consumed disk bytes by raw PDF files")
    object_count: int = Field(description="Total number of stored PDF blobs")
    last_ingested_at: str | None = Field(default=None, description="ISO-8601 UTC timestamp of latest PDF write")


class ParquetLakeBucketSummaryDTO(BaseModel):
    """Telemetry metrics for the MinIO structured parquet lake bucket."""

    bytes: int = Field(description="Total consumed bytes by structured parquet datasets")
    object_count: int = Field(description="Total count of parquet partition parts")
    last_ingested_at: str | None = Field(default=None, description="ISO-8601 UTC timestamp of latest lake update")


class PgvectorStoreSummaryDTO(BaseModel):
    """Aggregated table and index metrics for PostgreSQL pgvector storage."""

    embeddings_rows: int = Field(description="Row count in arxiv_paper_embeddings")
    embeddings_bytes: int = Field(description="Data disk bytes of arxiv_paper_embeddings")
    chunks_rows: int = Field(description="Row count in arxiv_paper_chunks")
    chunks_bytes: int = Field(description="Data disk bytes of arxiv_paper_chunks")
    indexes_bytes: int = Field(description="Combined disk bytes of HNSW and GIN indexes")
    total_bytes: int = Field(description="Total relation disk footprint of vector database")


class VmHostHeadroomSummaryDTO(BaseModel):
    """Telemetry metrics for the Ubuntu VM host filesystem headroom. ONLY entity with maximum capacity."""

    vm_name: str = Field(description="Hostname or label of the virtual machine")
    host: str = Field(description="IP or network address of VM host")
    total_bytes: int = Field(description="Total capacity of VM host filesystem volume in bytes")
    used_bytes: int = Field(description="Consumed capacity of VM host filesystem in bytes")
    available_bytes: int = Field(description="Free remaining headroom on VM host filesystem in bytes")
    used_pct: float = Field(description="Usage percentage of VM host disk volume")


class StorageDomainUtilizationDataDTO(BaseModel):
    """Hierarchical payload containing domain utilization metrics across the 4 storage zones."""

    raw_pdf_bucket: RawPdfBucketSummaryDTO = Field(description="MinIO Raw PDFs bucket consumption")
    parquet_lake_bucket: ParquetLakeBucketSummaryDTO = Field(description="MinIO Parquet lake consumption")
    pgvector_store: PgvectorStoreSummaryDTO = Field(description="PostgreSQL pgvector storage consumption")
    vm_host_disk: VmHostHeadroomSummaryDTO = Field(description="Ubuntu VM host disk headroom and quota")


class StorageDomainUtilizationResponseDTO(ApiResponseEnvelope[StorageDomainUtilizationDataDTO]):
    """Complete response envelope for GET /api/v1/storage/domain-utilization."""

    pass
