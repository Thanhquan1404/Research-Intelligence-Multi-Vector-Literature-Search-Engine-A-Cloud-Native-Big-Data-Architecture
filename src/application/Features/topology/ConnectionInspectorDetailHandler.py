"""Application feature handler for retrieving Connection Inspector deep diagnostics (Section 2)."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.topology.ConnectionInspectorDetailResponseDTO import (
    ConnectionInspectorDetailDataDTO,
    ConnectionInspectorDetailResponseDTO,
    ConnectionTelemetryMetricsDTO,
)
from src.domain.ports.system_topology_telemetry_port import SystemTopologyTelemetryPort


class ConnectionInspectorDetailHandler:
    """Orchestrates connection inspector diagnostics and compiles standardized detail DTO."""

    def __init__(
        self,
        telemetry_port: SystemTopologyTelemetryPort | None = None,
    ) -> None:
        self._port = telemetry_port

    def handle(self, connection_id: str) -> ConnectionInspectorDetailResponseDTO:
        """Query live connection diagnostics and wrap in standardized ApiResponseEnvelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"top-insp-{uuid.uuid4().hex[:8]}"

        raw_detail = (
            self._port.get_connection_inspector_detail(connection_id)
            if self._port
            else None
        )

        if raw_detail is None:
            return ConnectionInspectorDetailResponseDTO(
                status_code=404,
                success=False,
                message=f"Connection link '{connection_id}' not found in active topology.",
                data=None,
                timestamp=now_utc,
                correlation_id=correlation_id,
            )

        raw_metrics = raw_detail.get("telemetry_metrics")
        telemetry_metrics = None
        if raw_metrics:
            telemetry_metrics = ConnectionTelemetryMetricsDTO(
                round_trip_min_ms=raw_metrics.get("round_trip_min_ms"),
                round_trip_max_ms=raw_metrics.get("round_trip_max_ms"),
                active_socket_fd=raw_metrics.get("active_socket_fd"),
                wireguard_endpoint=raw_metrics.get("wireguard_endpoint"),
            )

        payload = ConnectionInspectorDetailDataDTO(
            connection_id=raw_detail["connection_id"],
            status=raw_detail["status"],
            latency_ms=raw_detail.get("latency_ms"),
            jitter_ms=raw_detail.get("jitter_ms"),
            packet_loss_pct=raw_detail.get("packet_loss_pct", 0.0),
            last_successful_handshake=raw_detail.get("last_successful_handshake"),
            consecutive_failures=raw_detail.get("consecutive_failures", 0),
            diagnostic_status=raw_detail.get("diagnostic_status", "UNKNOWN"),
            error_detail=raw_detail.get("error_detail"),
            telemetry_metrics=telemetry_metrics,
        )

        return ConnectionInspectorDetailResponseDTO(
            status_code=200,
            success=True,
            message=f"Connection telemetry for '{connection_id}' retrieved successfully.",
            data=payload,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
