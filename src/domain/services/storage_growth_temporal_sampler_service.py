"""Domain service: periodic temporal sampling and recording of cumulative storage growth."""

from __future__ import annotations

import asyncio
import datetime
import logging
from typing import Any

from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort
from src.domain.ports.postgres_storage_telemetry_port import (
    PostgresStorageTelemetryPort,
)
from src.domain.ports.storage_growth_history_repository_port import (
    StorageGrowthHistoryRepositoryPort,
)

logger = logging.getLogger(__name__)


class StorageGrowthTemporalSamplerService:
    """Service orchestrating live storage queries and appending temporal records to CSV repository."""

    def __init__(
        self,
        repository: StorageGrowthHistoryRepositoryPort,
        minio_port: MinioStorageTelemetryPort | None = None,
        postgres_port: PostgresStorageTelemetryPort | None = None,
    ) -> None:
        self._repository = repository
        self._minio_port = minio_port
        self._postgres_port = postgres_port

    def sample_and_record_snapshot(self) -> dict[str, Any]:
        """Query current storage footprints, calculate total bytes, and append to CSV repository."""
        raw_bytes = 0
        parquet_bytes = 0
        pgvector_bytes = 0

        # 1. MinIO Raw PDFs
        if self._minio_port is not None:
            try:
                raw_stats = self._minio_port.get_bucket_telemetry("raw-arxiv-pdfs")
                raw_bytes = int(raw_stats.get("bytes", 0))
            except Exception as exc:
                logger.warning("Failed to query MinIO raw-arxiv-pdfs for growth snapshot: %s", exc)

        # 2. MinIO Parquet Structured Lake
        if self._minio_port is not None:
            try:
                lake_stats = self._minio_port.get_bucket_telemetry("arxiv-parquet-lake")
                parquet_bytes = int(lake_stats.get("bytes", 0))
            except Exception as exc:
                logger.warning("Failed to query MinIO arxiv-parquet-lake for growth snapshot: %s", exc)

        # 3. PostgreSQL pgvector Store
        if self._postgres_port is not None:
            try:
                pg_stats = self._postgres_port.get_pgvector_domain_summary()
                pgvector_bytes = int(pg_stats.get("total_bytes", 0))
            except Exception as exc:
                logger.warning("Failed to query PostgreSQL pgvector for growth snapshot: %s", exc)

        total_bytes = raw_bytes + parquet_bytes + pgvector_bytes
        iso_now = datetime.datetime.now(datetime.timezone.utc).isoformat()

        record = {
            "timestamp_utc": iso_now,
            "raw_pdf_bytes": raw_bytes,
            "parquet_lake_bytes": parquet_bytes,
            "pgvector_bytes": pgvector_bytes,
            "total_bytes": total_bytes,
        }

        self._repository.append_snapshot(record)
        logger.info(
            "Temporal storage growth snapshot appended: raw=%d, parquet=%d, pgvector=%d, total=%d",
            raw_bytes,
            parquet_bytes,
            pgvector_bytes,
            total_bytes,
        )
        return record

    def ensure_baseline_sample_recorded(self) -> None:
        """Verify that the CSV repository has at least one snapshot; sample immediately if empty."""
        try:
            if self._repository.get_record_count() == 0:
                logger.info("Storage growth CSV is empty. Generating initial baseline snapshot...")
                self.sample_and_record_snapshot()
        except Exception as exc:
            logger.warning("Failed to check or record baseline storage snapshot: %s", exc)

    async def run_periodic_sampling_loop(
        self,
        interval_seconds: float = 900.0,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        """Asynchronous background loop running every 15 minutes (900s) to record snapshots."""
        logger.info("Starting storage growth temporal sampler loop (interval: %.1fs)...", interval_seconds)
        self.ensure_baseline_sample_recorded()

        while True:
            if stop_event is not None and stop_event.is_set():
                logger.info("Storage growth temporal sampler loop received stop signal.")
                break
            try:
                await asyncio.sleep(interval_seconds)
                self.sample_and_record_snapshot()
            except asyncio.CancelledError:
                logger.info("Storage growth temporal sampler task was cancelled.")
                break
            except Exception as exc:
                logger.error("Error during periodic storage growth sampling: %s", exc, exc_info=True)
