"""Domain port interface for temporal storage growth history persistence and retrieval."""

from __future__ import annotations

import datetime
from typing import Any, Protocol


class StorageGrowthHistoryRepositoryPort(Protocol):
    """Protocol for recording and querying cumulative lakehouse storage growth history."""

    def append_snapshot(self, record: dict[str, Any]) -> None:
        """Append an individual temporal storage snapshot record.

        Args:
            record: Dictionary containing 'timestamp_utc', 'raw_pdf_bytes',
                    'parquet_lake_bytes', 'pgvector_bytes', and 'total_bytes'.
        """
        ...

    def query_history(
        self,
        start_time_utc: datetime.datetime,
        end_time_utc: datetime.datetime,
        bucket_unit: str = "hours",
    ) -> list[dict[str, Any]]:
        """Query historical snapshots within a time window, aggregated by bucket_unit.

        Args:
            start_time_utc: Earliest timestamp boundary (inclusive).
            end_time_utc: Latest timestamp boundary (inclusive).
            bucket_unit: Downsampling aggregation resolution ('6h', 'hours', 'weeks', 'months', 'years').

        Returns:
            List of aggregated storage growth points ordered chronologically.
        """
        ...

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        """Retrieve the most recent temporal storage snapshot, or None if empty."""
        ...

    def get_record_count(self) -> int:
        """Return the total number of recorded temporal snapshots."""
        ...
