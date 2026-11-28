"""Application feature handler for retrieving cumulative storage growth history with downsampling constraints."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.storage.StorageGrowthHistoryResponseDTO import (
    StorageGrowthHistoryDataDTO,
    StorageGrowthHistoryResponseDTO,
    StorageGrowthPointDTO,
)
from src.domain.ports.storage_growth_history_repository_port import (
    StorageGrowthHistoryRepositoryPort,
)


class StorageGrowthHistoryHandler:
    """Orchestrates temporal storage queries, timeframe window filtering, and downsampling bucketing."""

    def __init__(self, repository: StorageGrowthHistoryRepositoryPort) -> None:
        self._repository = repository

    def handle(self, unit: str = "hours") -> StorageGrowthHistoryResponseDTO:
        """Fetch temporal storage history and compile standardized response envelope.

        Applies strict user-defined timeframe constraints:
          - '6h': Past 6 hours (raw 15-minute points)
          - 'hours': Past 7 days (hourly downsampling buckets, max 168 points)
          - 'weeks': Past 3 months / 90 days (weekly downsampling buckets, max ~13 points)
          - 'months': Past 12 months / 365 days (monthly downsampling buckets, max 12 points)
          - 'years': Past 10 years / 3650 days (yearly downsampling buckets, max 10 points)
        """
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        correlation_id = f"req-growth-{uuid.uuid4().hex[:8]}"

        unit_clean = unit.lower().strip()
        if unit_clean in ("6h", "6-hours", "6hours"):
            normalized_unit = "6h"
            start_time = now_utc - datetime.timedelta(hours=6)
            bucket_unit = "6h"
        elif unit_clean in ("hours", "hour", "1h", "7d", "week"):
            normalized_unit = "hours"
            start_time = now_utc - datetime.timedelta(days=7)
            bucket_unit = "hours"
        elif unit_clean in ("weeks", "week", "3m", "3months"):
            normalized_unit = "weeks"
            start_time = now_utc - datetime.timedelta(days=90)
            bucket_unit = "weeks"
        elif unit_clean in ("months", "month", "12m", "1y", "year"):
            normalized_unit = "months"
            start_time = now_utc - datetime.timedelta(days=365)
            bucket_unit = "months"
        elif unit_clean in ("years", "year", "10y", "10years"):
            normalized_unit = "years"
            start_time = now_utc - datetime.timedelta(days=3650)
            bucket_unit = "years"
        else:
            normalized_unit = "hours"
            start_time = now_utc - datetime.timedelta(days=7)
            bucket_unit = "hours"

        raw_points = self._repository.query_history(
            start_time_utc=start_time,
            end_time_utc=now_utc,
            bucket_unit=bucket_unit,
        )

        points = [
            StorageGrowthPointDTO(
                timestamp=p["timestamp"],
                raw_pdf_bytes=p["raw_pdf_bytes"],
                parquet_lake_bytes=p["parquet_lake_bytes"],
                pgvector_bytes=p["pgvector_bytes"],
                total_bytes=p["total_bytes"],
            )
            for p in raw_points
        ]

        payload = StorageGrowthHistoryDataDTO(
            unit=normalized_unit,
            start_time=start_time.isoformat(),
            end_time=now_utc.isoformat(),
            total_points=len(points),
            points=points,
        )

        return StorageGrowthHistoryResponseDTO(
            status_code=200,
            success=True,
            message=f"Storage growth history retrieved successfully for unit '{normalized_unit}'.",
            data=payload,
            timestamp=now_utc.isoformat(),
            correlation_id=correlation_id,
        )
