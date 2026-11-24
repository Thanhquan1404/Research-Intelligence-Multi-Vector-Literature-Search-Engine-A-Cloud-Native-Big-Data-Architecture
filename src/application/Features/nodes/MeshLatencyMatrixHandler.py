"""Application feature handler for retrieving Tailscale WireGuard Mesh Latency Matrix telemetry."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.nodes.MeshLatencyMatrixResponseDTO import (
    MeshLatencyMatrixDataDTO,
    MeshLatencyMatrixResponseDTO,
    MeshLinkItemDTO,
)
from src.domain.ports.node_health_network_prober_port import (
    NodeHealthNetworkProberPort,
)


class MeshLatencyMatrixHandler:
    """Orchestrates mesh link probing and compiles standardized latency matrix."""

    def __init__(
        self,
        prober_port: NodeHealthNetworkProberPort | None = None,
    ) -> None:
        self._prober = prober_port

    def handle(self) -> MeshLatencyMatrixResponseDTO:
        """Measure mesh links and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-mesh-{uuid.uuid4().hex[:8]}"

        raw_links = self._prober.probe_mesh_latency_matrix() if self._prober else []

        links = [
            MeshLinkItemDTO(
                source_node=l.get("source_node", ""),
                destination_target=l.get("destination_target", ""),
                transport_layer=l.get("transport_layer", ""),
                ping_ms=l.get("ping_ms"),
                packet_loss_pct=l.get("packet_loss_pct"),
                route_link=l.get("route_link", ""),
                is_empirically_measured=bool(l.get("is_empirically_measured")),
            )
            for l in raw_links
        ]

        data = MeshLatencyMatrixDataDTO(
            mtu=1280,
            links=links,
        )

        return MeshLatencyMatrixResponseDTO(
            status_code=200,
            success=True,
            message="Tailscale mesh latency matrix retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
