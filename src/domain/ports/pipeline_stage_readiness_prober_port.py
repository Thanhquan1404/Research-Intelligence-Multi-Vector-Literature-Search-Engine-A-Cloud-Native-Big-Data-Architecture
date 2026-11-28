"""Domain port interface for active fail-closed pipeline stage readiness probing."""

from __future__ import annotations

from typing import Protocol

from src.domain.entities.ingestion_worker_state import PipelineReadinessReport


class PipelineStageReadinessProberPort(Protocol):
    """Port probing all mandatory pipeline stages before execution."""

    def probe_all_stages(self) -> PipelineReadinessReport:
        """Probe arXiv API, Kafka (when enabled), MinIO, pgvector, and SPECTER2."""
        ...
