"""DTO schemas for the Tailscale Mesh Latency Matrix endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class MeshLinkItemDTO(BaseModel):
    """Telemetry record for an individual inter-node Tailscale network link."""

    source_node: str = Field(description="Originating host node label")
    destination_target: str = Field(description="Target destination host label")
    transport_layer: str = Field(description="Transport protocol and port mapping")
    ping_ms: float | None = Field(default=None, description="Roundtrip latency in milliseconds (None if unmeasured/offline)")
    packet_loss_pct: float | None = Field(default=None, description="Packet loss percentage")
    route_link: str = Field(description="Routing mechanism (e.g. Direct WireGuard)")
    is_empirically_measured: bool = Field(description="True if measured directly by host prober, False if remote-to-remote")


class MeshLatencyMatrixDataDTO(BaseModel):
    """Payload containing Tailscale mesh latency matrix."""

    mtu: int = Field(default=1280, description="WireGuard Maximum Transmission Unit (MTU)")
    links: list[MeshLinkItemDTO] = Field(default_factory=list, description="List of monitored network links")


class MeshLatencyMatrixResponseDTO(ApiResponseEnvelope[MeshLatencyMatrixDataDTO]):
    """Standardized response envelope for GET /api/v1/nodes/mesh-matrix."""

    pass
