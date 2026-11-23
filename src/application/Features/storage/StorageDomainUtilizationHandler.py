"""Application feature handler for retrieving Storage Domain Quota Utilization telemetry."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.storage.StorageDomainUtilizationResponseDTO import (
    ParquetLakeBucketSummaryDTO,
    PgvectorStoreSummaryDTO,
    RawPdfBucketSummaryDTO,
    StorageDomainUtilizationDataDTO,
    StorageDomainUtilizationResponseDTO,
)
from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort
from src.domain.ports.postgres_storage_telemetry_port import (
    PostgresStorageTelemetryPort,
)


class StorageDomainUtilizationHandler:
    """Orchestrates the retrieval of storage domain metrics across the 3 observable storage zones."""

    def __init__(
        self,
        minio_port: MinioStorageTelemetryPort | None = None,
        postgres_port: PostgresStorageTelemetryPort | None = None,
    ) -> None:
        self._minio_port = minio_port
        self._postgres_port = postgres_port

    def handle(self) -> StorageDomainUtilizationResponseDTO:
        """Fetch storage domain telemetry and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-domain-{uuid.uuid4().hex[:8]}"

        # 1. MinIO Raw PDFs Bucket (Actual consumption only; no fake quota)
        if self._minio_port is not None:
            raw_stats = self._minio_port.get_bucket_telemetry("raw-arxiv-pdfs")
            raw_pdf_bucket = RawPdfBucketSummaryDTO(
                bytes=raw_stats.get("bytes", 0),
                object_count=raw_stats.get("object_count", 0),
                last_ingested_at=raw_stats.get("last_ingested_at"),
            )
        else:
            raw_pdf_bucket = RawPdfBucketSummaryDTO(
                bytes=0,
                object_count=0,
                last_ingested_at=None,
            )

        # 2. MinIO Parquet Structured Lake (Actual consumption only; no fake quota)
        if self._minio_port is not None:
            lake_stats = self._minio_port.get_bucket_telemetry("arxiv-parquet-lake")
            parquet_lake_bucket = ParquetLakeBucketSummaryDTO(
                bytes=lake_stats.get("bytes", 0),
                object_count=lake_stats.get("object_count", 0),
                last_ingested_at=lake_stats.get("last_ingested_at"),
            )
        else:
            parquet_lake_bucket = ParquetLakeBucketSummaryDTO(
                bytes=0,
                object_count=0,
                last_ingested_at=None,
            )

        # 3. PostgreSQL pgvector Storage (Actual consumption only; no fake quota)
        if self._postgres_port is not None:
            pg_stats = self._postgres_port.get_pgvector_domain_summary()
            pgvector_store = PgvectorStoreSummaryDTO(
                embeddings_rows=pg_stats.get("embeddings_rows", 0),
                embeddings_bytes=pg_stats.get("embeddings_bytes", 0),
                chunks_rows=pg_stats.get("chunks_rows", 0),
                chunks_bytes=pg_stats.get("chunks_bytes", 0),
                indexes_bytes=pg_stats.get("indexes_bytes", 0),
                total_bytes=pg_stats.get("total_bytes", 0),
            )
        else:
            pgvector_store = PgvectorStoreSummaryDTO(
                embeddings_rows=0,
                embeddings_bytes=0,
                chunks_rows=0,
                chunks_bytes=0,
                indexes_bytes=0,
                total_bytes=0,
            )

        data = StorageDomainUtilizationDataDTO(
            raw_pdf_bucket=raw_pdf_bucket,
            parquet_lake_bucket=parquet_lake_bucket,
            pgvector_store=pgvector_store,
        )

        return StorageDomainUtilizationResponseDTO(
            status_code=200,
            success=True,
            message="Storage domain quota utilization retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
