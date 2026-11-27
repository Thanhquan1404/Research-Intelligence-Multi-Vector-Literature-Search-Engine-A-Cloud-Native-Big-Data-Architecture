"""Handler for GET /api/v1/worker/overview computing real empirical KPIs from cycle history."""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timedelta, timezone

from src.application.DTO.worker.WorkerOverviewResponseDTO import (
    WorkerKpiAggregatesDTO,
    WorkerOverviewResponseDTO,
    WorkerTrendPointDTO,
)
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)

_WINDOW_HOURS: dict[str, int] = {
    "6h": 6,
    "24h": 24,
    "7d": 168,
    "30d": 720,
}


class WorkerOverviewHandler:
    """Computes strict zero-fallback KPIs and execution trends from persisted cycle history."""

    def __init__(self, state_repository: IngestionWorkerStateRepositoryPort) -> None:
        self._repo = state_repository

    def execute(self, time_window: str = "24h") -> WorkerOverviewResponseDTO:
        """Aggregate real cycle reports within the requested time window."""
        window_key = time_window if time_window in _WINDOW_HOURS else "24h"
        cutoff = datetime.now(timezone.utc) - timedelta(hours=_WINDOW_HOURS[window_key])

        all_cycles = self._repo.list_recent_cycles(limit=200)
        filtered = []
        for cyc in all_cycles:
            try:
                started_dt = datetime.fromisoformat(cyc.started_at_utc)
                if started_dt.tzinfo is None:
                    started_dt = started_dt.replace(tzinfo=timezone.utc)
                if started_dt >= cutoff:
                    filtered.append((started_dt, cyc))
            except ValueError:
                continue

        total = len(filtered)
        success_count = sum(1 for _, c in filtered if c.status == "SUCCESS")
        failed_count = sum(1 for _, c in filtered if c.status == "FAILED")
        blocked_count = sum(1 for _, c in filtered if c.status == "BLOCKED")

        # Strict nullability: never invent fake rates or durations when 0 cycles exist
        executed_count = success_count + failed_count
        success_rate_pct = (
            round((success_count / executed_count) * 100.0, 2)
            if executed_count > 0
            else None
        )
        durations = [
            c.duration_seconds
            for _, c in filtered
            if c.duration_seconds is not None and c.status in ("SUCCESS", "FAILED")
        ]
        avg_duration = (
            round(sum(durations) / len(durations), 2) if durations else None
        )

        # Group chronological buckets (by hour for 6h/24h, by day for 7d/30d)
        buckets: OrderedDict[str, dict[str, int]] = OrderedDict()
        for started_dt, cyc in sorted(filtered, key=lambda pair: pair[0]):
            if window_key in ("6h", "24h"):
                bucket_key = started_dt.replace(minute=0, second=0, microsecond=0).isoformat()
            else:
                bucket_key = started_dt.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()

            if bucket_key not in buckets:
                buckets[bucket_key] = {"success": 0, "failed": 0, "blocked": 0}
            if cyc.status == "SUCCESS":
                buckets[bucket_key]["success"] += 1
            elif cyc.status == "FAILED":
                buckets[bucket_key]["failed"] += 1
            elif cyc.status == "BLOCKED":
                buckets[bucket_key]["blocked"] += 1

        trend = [
            WorkerTrendPointDTO(
                timestamp_utc=ts,
                success=counts["success"],
                failed=counts["failed"],
                blocked=counts["blocked"],
            )
            for ts, counts in buckets.items()
        ]

        return WorkerOverviewResponseDTO(
            time_window=window_key,
            kpis=WorkerKpiAggregatesDTO(
                total_cycles=total,
                success_cycles=success_count,
                failed_cycles=failed_count,
                blocked_cycles=blocked_count,
                success_rate_pct=success_rate_pct,
                avg_duration_seconds=avg_duration,
                total_papers_discovered=sum(c.discovered_count for _, c in filtered),
                total_papers_downloaded=sum(c.downloaded_count for _, c in filtered),
                total_papers_structured=sum(c.structured_count for _, c in filtered),
                total_papers_vectorized=sum(c.vectorized_count for _, c in filtered),
            ),
            trend=trend,
        )
