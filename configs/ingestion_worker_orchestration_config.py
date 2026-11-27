"""Configuration dataclass for the standalone Managed Data Ingestion Worker."""

from __future__ import annotations

import os
from dataclasses import dataclass

from src.shared.dot_env_file_loader import load_dot_env


def _parse_categories(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ("cs.AI", "cs.LG", "cs.CL")
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return tuple(items) if items else ("cs.AI", "cs.LG", "cs.CL")


@dataclass(frozen=True)
class IngestionWorkerOrchestrationConfig:
    """Typed initial configuration loaded from .env for scripts/run_worker.py."""

    loop_interval_seconds: int = 3600
    paper_limit: int = 25
    categories: tuple[str, ...] = ("cs.AI", "cs.LG", "cs.CL")
    run_on_startup: bool = False
    force_download: bool = False
    run_audit: bool = True
    run_vectorization: bool = True
    heartbeat_interval_seconds: float = 5.0
    heartbeat_stale_threshold_seconds: float = 15.0
    probe_timeout_seconds: float = 2.5
    state_dir: str = "data/worker"
    max_history_entries: int = 50

    @classmethod
    def from_env(cls) -> IngestionWorkerOrchestrationConfig:
        """Load initial worker configuration from .env / environment variables."""
        load_dot_env()
        return cls(
            loop_interval_seconds=max(
                60, int(os.getenv("INGESTION_WORKER_LOOP_INTERVAL_SECONDS", "3600"))
            ),
            paper_limit=max(
                1, min(200, int(os.getenv("INGESTION_WORKER_PAPER_LIMIT", "25")))
            ),
            categories=_parse_categories(os.getenv("INGESTION_WORKER_CATEGORIES")),
            run_on_startup=os.getenv("INGESTION_WORKER_RUN_ON_STARTUP", "false").lower()
            in ("true", "1", "yes"),
            force_download=os.getenv("INGESTION_WORKER_FORCE_DOWNLOAD", "false").lower()
            in ("true", "1", "yes"),
            run_audit=os.getenv("INGESTION_WORKER_RUN_AUDIT", "true").lower()
            in ("true", "1", "yes"),
            run_vectorization=os.getenv(
                "INGESTION_WORKER_RUN_VECTORIZATION", "true"
            ).lower()
            in ("true", "1", "yes"),
            heartbeat_interval_seconds=float(
                os.getenv("INGESTION_WORKER_HEARTBEAT_INTERVAL_SECONDS", "5.0")
            ),
            heartbeat_stale_threshold_seconds=float(
                os.getenv("INGESTION_WORKER_HEARTBEAT_STALE_SECONDS", "15.0")
            ),
            probe_timeout_seconds=float(
                os.getenv("INGESTION_WORKER_PROBE_TIMEOUT_SECONDS", "2.5")
            ),
            state_dir=os.getenv("INGESTION_WORKER_STATE_DIR", "data/worker"),
            max_history_entries=max(
                5, int(os.getenv("INGESTION_WORKER_MAX_HISTORY_ENTRIES", "50"))
            ),
        )
