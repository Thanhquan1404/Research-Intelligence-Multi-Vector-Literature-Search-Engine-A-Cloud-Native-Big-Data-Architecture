"""Infrastructure repository: append-only CSV persistence and temporal query engine for storage growth."""

from __future__ import annotations

import csv
import datetime
import logging
import os
from pathlib import Path
import threading
from typing import Any

from configs.filesystem_storage_path_config import StoragePathConfig
from src.domain.ports.storage_growth_history_repository_port import (
    StorageGrowthHistoryRepositoryPort,
)

logger = logging.getLogger(__name__)

CSV_HEADERS = [
    "timestamp_utc",
    "raw_pdf_bytes",
    "parquet_lake_bytes",
    "pgvector_bytes",
    "total_bytes",
]


class CsvStorageGrowthHistoryRepository(StorageGrowthHistoryRepositoryPort):
    """Concrete filesystem repository persisting temporal storage snapshots to an append-only CSV file."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        if file_path is None:
            config = StoragePathConfig()
            self._file_path = config.resolved_data_dir / "telemetry" / "storage_growth_history.csv"
        else:
            self._file_path = Path(file_path)

        self._lock = threading.Lock()
        self._ensure_file_initialized()

    def _ensure_file_initialized(self) -> None:
        """Create parent directory and write CSV header if file does not exist or is empty."""
        with self._lock:
            self._file_path.parent.mkdir(parents=True, exist_ok=True)
            if not self._file_path.exists() or self._file_path.stat().st_size == 0:
                with open(self._file_path, mode="w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(CSV_HEADERS)

    def append_snapshot(self, record: dict[str, Any]) -> None:
        """Atomically append a single temporal storage snapshot to the CSV file."""
        ts = record.get("timestamp_utc")
        if isinstance(ts, datetime.datetime):
            ts_str = ts.astimezone(datetime.timezone.utc).isoformat()
        elif isinstance(ts, str):
            ts_str = ts
        else:
            ts_str = datetime.datetime.now(datetime.timezone.utc).isoformat()

        row = [
            ts_str,
            int(record.get("raw_pdf_bytes", 0)),
            int(record.get("parquet_lake_bytes", 0)),
            int(record.get("pgvector_bytes", 0)),
            int(record.get("total_bytes", 0)),
        ]

        with self._lock:
            with open(self._file_path, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(row)

    def _parse_row(self, row: dict[str, str]) -> dict[str, Any] | None:
        """Parse raw CSV row into typed temporal snapshot."""
        try:
            ts_str = row["timestamp_utc"].strip()
            # Parse ISO-8601 timestamp
            dt = datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            return {
                "timestamp_dt": dt,
                "timestamp": dt.astimezone(datetime.timezone.utc).isoformat(),
                "raw_pdf_bytes": int(row["raw_pdf_bytes"]),
                "parquet_lake_bytes": int(row["parquet_lake_bytes"]),
                "pgvector_bytes": int(row["pgvector_bytes"]),
                "total_bytes": int(row["total_bytes"]),
            }
        except (ValueError, KeyError) as err:
            logger.warning("Corrupt or invalid row encountered in storage CSV: %s (err: %s)", row, err)
            return None

    def _bucket_key(self, dt: datetime.datetime, bucket_unit: str) -> str:
        """Generate bucket key for downsampling aggregation."""
        utc_dt = dt.astimezone(datetime.timezone.utc)
        if bucket_unit in ("6h", "raw"):
            # Raw resolution (no bucketing key, unique per minute)
            return utc_dt.strftime("%Y-%m-%d %H:%M")
        elif bucket_unit == "hours":
            # 1-hour bucket
            return utc_dt.strftime("%Y-%m-%d %H:00")
        elif bucket_unit == "weeks":
            # 1-week bucket: Year + ISO week number
            return utc_dt.strftime("%G-W%V")
        elif bucket_unit == "months":
            # 1-month bucket: Year + Month
            return utc_dt.strftime("%Y-%m")
        elif bucket_unit == "years":
            # 1-year bucket
            return utc_dt.strftime("%Y")
        return utc_dt.strftime("%Y-%m-%d %H:00")

    def query_history(
        self,
        start_time_utc: datetime.datetime,
        end_time_utc: datetime.datetime,
        bucket_unit: str = "hours",
    ) -> list[dict[str, Any]]:
        """Query snapshots within [start_time_utc, end_time_utc] with downsampling bucketing."""
        if not self._file_path.exists():
            return []

        start_tz = start_time_utc if start_time_utc.tzinfo else start_time_utc.replace(tzinfo=datetime.timezone.utc)
        end_tz = end_time_utc if end_time_utc.tzinfo else end_time_utc.replace(tzinfo=datetime.timezone.utc)

        raw_points: list[dict[str, Any]] = []

        with self._lock:
            with open(self._file_path, mode="r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    parsed = self._parse_row(row)
                    if parsed and start_tz <= parsed["timestamp_dt"] <= end_tz:
                        raw_points.append(parsed)

        if not raw_points:
            return []

        # Sort chronologically
        raw_points.sort(key=lambda p: p["timestamp_dt"])

        # If 6h or raw, return all raw points within boundary
        if bucket_unit == "6h":
            return [
                {
                    "timestamp": p["timestamp"],
                    "raw_pdf_bytes": p["raw_pdf_bytes"],
                    "parquet_lake_bytes": p["parquet_lake_bytes"],
                    "pgvector_bytes": p["pgvector_bytes"],
                    "total_bytes": p["total_bytes"],
                }
                for p in raw_points
            ]

        # Apply downsampling: group by bucket_key and retain the latest point per bucket
        buckets: dict[str, dict[str, Any]] = {}
        for p in raw_points:
            b_key = self._bucket_key(p["timestamp_dt"], bucket_unit)
            buckets[b_key] = p  # Latest point overwrites earlier point in same bucket

        # Extract sorted downsampled points
        downsampled = sorted(buckets.values(), key=lambda p: p["timestamp_dt"])

        return [
            {
                "timestamp": p["timestamp"],
                "raw_pdf_bytes": p["raw_pdf_bytes"],
                "parquet_lake_bytes": p["parquet_lake_bytes"],
                "pgvector_bytes": p["pgvector_bytes"],
                "total_bytes": p["total_bytes"],
            }
            for p in downsampled
        ]

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        """Read and return the latest recorded snapshot from the CSV file."""
        if not self._file_path.exists():
            return None

        last_row = None
        with self._lock:
            with open(self._file_path, mode="r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    last_row = row

        if last_row:
            parsed = self._parse_row(last_row)
            if parsed:
                return {
                    "timestamp": parsed["timestamp"],
                    "raw_pdf_bytes": parsed["raw_pdf_bytes"],
                    "parquet_lake_bytes": parsed["parquet_lake_bytes"],
                    "pgvector_bytes": parsed["pgvector_bytes"],
                    "total_bytes": parsed["total_bytes"],
                }
        return None

    def get_record_count(self) -> int:
        """Count total snapshot rows excluding header."""
        if not self._file_path.exists():
            return 0
        count = 0
        with self._lock:
            with open(self._file_path, mode="r", newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader, None)  # Skip header
                for _ in reader:
                    count += 1
        return count
