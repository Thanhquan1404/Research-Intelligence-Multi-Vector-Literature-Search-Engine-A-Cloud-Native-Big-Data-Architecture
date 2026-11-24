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


class StorageDomainUtilizationDataDTO(BaseModel):
    """Hierarchical payload containing domain utilization metrics across the 3 observable storage zones."""

    raw_pdf_bucket: RawPdfBucketSummaryDTO = Field(description="MinIO Raw PDFs bucket consumption")
    parquet_lake_bucket: ParquetLakeBucketSummaryDTO = Field(description="MinIO Parquet lake consumption")
    pgvector_store: PgvectorStoreSummaryDTO = Field(description="PostgreSQL pgvector storage consumption")


class StorageDomainUtilizationResponseDTO(ApiResponseEnvelope[StorageDomainUtilizationDataDTO]):
    """Complete response envelope for GET /api/v1/storage/domain-utilization."""

    pass
