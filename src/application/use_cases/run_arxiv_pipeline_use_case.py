"""Primary Use Case: Orchestrates the end-to-end arXiv pipeline via sequential stations."""

from __future__ import annotations

from typing import Any

from src.application.stations.arxiv_api_connectivity_health_station import (
    ArxivApiConnectivityHealthStation,
)
from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)
from src.application.stations.arxiv_paper_structuring_station import (
    ArxivPaperStructuringStation,
)
from src.application.stations.arxiv_quality_audit_station import (
    ArxivQualityAuditStation,
)
from src.application.stations.pipeline_station_protocol import StationResult


class RunArxivPipelineUseCase:
    """Primary application use case executing the sequential arXiv pipeline stations."""

    def __init__(
        self,
        health_station: ArxivApiConnectivityHealthStation | None = None,
        ingest_station: ArxivPaperIngestionStation | None = None,
        structuring_station: ArxivPaperStructuringStation | None = None,
        audit_station: ArxivQualityAuditStation | None = None,
        *,
        skip_health_check: bool = False,
        skip_ingest: bool = False,
        run_audit: bool = True,
    ) -> None:
        self._health_station = health_station
        self._ingest_station = ingest_station
        self._structuring_station = structuring_station
        self._audit_station = audit_station
        self._skip_health = skip_health_check
        self._skip_ingest = skip_ingest
        self._run_audit = run_audit

    def execute(self) -> dict[str, Any]:
        """Run all configured pipeline stations in sequence and return consolidated results."""
        station_results: list[StationResult] = []
        overall_status = "OK"

        # Station 1: Connectivity Health Check
        if not self._skip_health and self._health_station is not None:
            health_res = self._health_station.execute()
            station_results.append(health_res)
            if health_res.status == "FAIL":
                return {
                    "status": "FAIL",
                    "station_results": station_results,
                    "error": f"Health check failed: {health_res.error}",
                }

        # Station 2: Metadata Discovery and PDF Ingestion
        if not self._skip_ingest and self._ingest_station is not None:
            ingest_res = self._ingest_station.execute()
            station_results.append(ingest_res)
            if ingest_res.status == "FAIL":
                overall_status = "WARNING"

        # Station 3: Structuring & Quality Gate
        structuring_summary: dict[str, Any] = {}
        if self._structuring_station is not None:
            structuring_res = self._structuring_station.execute()
            station_results.append(structuring_res)
            structuring_summary = structuring_res.details.get("summary", {})
            if structuring_res.status in ("WARNING", "FAIL"):
                overall_status = "WARNING"

        # Station 4: Quality Audit
        audit_details: dict[str, Any] = {}
        if self._run_audit and self._audit_station is not None:
            audit_res = self._audit_station.execute()
            station_results.append(audit_res)
            audit_details = audit_res.details
            if audit_res.status in ("WARNING", "FAIL"):
                overall_status = "WARNING"

        return {
            "status": overall_status,
            "station_results": station_results,
            "summary": structuring_summary,
            "audit": audit_details,
        }
