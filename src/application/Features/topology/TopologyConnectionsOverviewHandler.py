"""Application feature handler for retrieving System Topology connections overview (Section 1)."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.topology.TopologyConnectionsOverviewResponseDTO import (
    TopologyConnectionItemDTO,
    TopologyConnectionsOverviewDataDTO,
    TopologyConnectionsOverviewResponseDTO,
    TopologyConnectionSummaryDTO,
)
from src.domain.ports.system_topology_telemetry_port import SystemTopologyTelemetryPort


class TopologyConnectionsOverviewHandler:
    """Orchestrates system topology probes and compiles standardized connections overview DTO."""

    def __init__(
        self,
        telemetry_port: SystemTopologyTelemetryPort | None = None,
    ) -> None:
        self._port = telemetry_port

    def handle(self) -> TopologyConnectionsOverviewResponseDTO:
        """Query live connection statuses and wrap in standardized ApiResponseEnvelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"top-ovw-{uuid.uuid4().hex[:8]}"

        raw_data = self._port.get_topology_connections_overview() if self._port else {}

        raw_summary = raw_data.get("summary", {})
        summary = TopologyConnectionSummaryDTO(
            total_connections=raw_summary.get("total_connections", 0),
            connected_count=raw_summary.get("connected_count", 0),
            degraded_count=raw_summary.get("degraded_count", 0),
            disconnected_count=raw_summary.get("disconnected_count", 0),
            global_avg_latency_ms=raw_summary.get("global_avg_latency_ms"),
        )

        connections = [
            TopologyConnectionItemDTO(
                id=c["id"],
                status=c["status"],
                latency_ms=c.get("latency_ms"),
                last_heartbeat=c.get("last_heartbeat", now_utc),
                is_active=c.get("is_active", False),
            )
            for c in raw_data.get("connections", [])
        ]

        payload = TopologyConnectionsOverviewDataDTO(
            summary=summary,
            connections=connections,
        )

        return TopologyConnectionsOverviewResponseDTO(
            status_code=200,
            success=True,
            message="System topology connections overview retrieved successfully.",
            data=payload,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
