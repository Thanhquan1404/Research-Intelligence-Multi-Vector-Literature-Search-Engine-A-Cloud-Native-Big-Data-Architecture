"""DTO schemas for the System Topology Connections Overview endpoint (Section 1)."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class TopologyConnectionSummaryDTO(BaseModel):
    """Aggregate summary statistics of topology connections."""

    total_connections: int = Field(description="Total count of monitored topology connection links")
    connected_count: int = Field(description="Count of currently connected links")
    degraded_count: int = Field(description="Count of degraded links")
    disconnected_count: int = Field(description="Count of disconnected links")
    global_avg_latency_ms: float | None = Field(
        default=None, description="Average roundtrip latency across all active links in ms"
    )


class TopologyConnectionItemDTO(BaseModel):
    """Dynamic operational telemetry for an individual topology link."""

    id: str = Field(description="Unique connection identifier (e.g., conn-1, conn-7)")
    status: str = Field(description="Connection operational status (CONNECTED, DEGRADED, DISCONNECTED)")
    latency_ms: float | None = Field(
        default=None, description="Current roundtrip probe latency in ms (None if DISCONNECTED)"
    )
    last_heartbeat: str = Field(description="ISO-8601 UTC timestamp of latest heartbeat")
    is_active: bool = Field(description="Whether the connection link is actively passing traffic")


class TopologyConnectionsOverviewDataDTO(BaseModel):
    """Hierarchical data payload for the topology connections overview."""

    summary: TopologyConnectionSummaryDTO = Field(description="Aggregate connectivity summary")
    connections: list[TopologyConnectionItemDTO] = Field(
        default_factory=list, description="List of dynamic connection link telemetry records"
    )


class TopologyConnectionsOverviewResponseDTO(ApiResponseEnvelope[TopologyConnectionsOverviewDataDTO]):
    """Standardized response envelope for the topology connections overview endpoint."""
    pass
