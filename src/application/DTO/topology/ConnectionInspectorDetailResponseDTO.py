"""DTO schemas for the Connection Inspector Detail endpoint (Section 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class ConnectionTelemetryMetricsDTO(BaseModel):
    """Detailed low-level telemetry metrics for an active connection."""

    round_trip_min_ms: float | None = Field(default=None, description="Minimum observed RTT in milliseconds")
    round_trip_max_ms: float | None = Field(default=None, description="Maximum observed RTT in milliseconds")
    active_socket_fd: int | None = Field(default=None, description="Active OS socket file descriptor number")
    wireguard_endpoint: str | None = Field(default=None, description="WireGuard peer endpoint address and port")


class ConnectionInspectorDetailDataDTO(BaseModel):
    """Hierarchical telemetry payload for deep connection inspection."""

    connection_id: str = Field(description="Unique connection identifier (e.g., conn-1, conn-7)")
    status: str = Field(description="Connection operational status (CONNECTED, DEGRADED, DISCONNECTED)")
    latency_ms: float | None = Field(
        default=None, description="Current roundtrip latency in ms (None if DISCONNECTED)"
    )
    jitter_ms: float | None = Field(
        default=None, description="Measured network latency jitter in ms"
    )
    packet_loss_pct: float = Field(
        default=0.0, description="Packet loss percentage (0.0% to 100.0%)"
    )
    last_successful_handshake: str | None = Field(
        default=None, description="ISO-8601 UTC timestamp of last verified handshake"
    )
    consecutive_failures: int = Field(
        default=0, description="Number of consecutive probe failures observed"
    )
    diagnostic_status: str = Field(
        description="High-level health category (HEALTHY, WARNING, CRITICAL)"
    )
    error_detail: str | None = Field(
        default=None, description="Detailed diagnostic error string when disconnected or degraded"
    )
    telemetry_metrics: ConnectionTelemetryMetricsDTO | None = Field(
        default=None, description="Detailed socket metrics if link is active, None if down"
    )


class ConnectionInspectorDetailResponseDTO(ApiResponseEnvelope[ConnectionInspectorDetailDataDTO]):
    """Standardized response envelope for the connection inspector detail endpoint."""
    pass
