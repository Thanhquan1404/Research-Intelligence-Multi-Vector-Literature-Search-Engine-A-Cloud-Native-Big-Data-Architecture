"""Application use case: Orchestrates end-to-end vectorization of arXiv papers."""

from __future__ import annotations

import logging
from typing import Any

from src.application.stations.arxiv_paper_vectorization_station import (
    ArxivPaperVectorizationStation,
)
from src.application.stations.pipeline_station_protocol import StationResult

logger = logging.getLogger(__name__)


class VectorizeArxivParquetUseCase:
    """Use case driving the paper vectorization station with telemetry and metrics."""

    def __init__(self, vectorization_station: ArxivPaperVectorizationStation) -> None:
        self._station = vectorization_station

    def execute(self) -> dict[str, Any]:
        """Execute vectorization and return summary metrics."""
        logger.info("Starting VectorizeArxivParquetUseCase execution...")
        result: StationResult = self._station.execute()

        summary = {
            "status": result.status,
            "station": result.station_name,
            "details": result.details,
            "error": result.error,
        }
        logger.info(
            "Vectorization completed with status '%s': %d papers processed.",
            result.status,
            result.details.get("papers_vectorized", 0),
        )
        return summary
