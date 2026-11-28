"""Application feature handler for retrieving cluster Node Health overview telemetry."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.nodes.NodeHealthOverviewResponseDTO import (
    NodeDetailDTO,
    NodeHealthOverviewDataDTO,
    NodeHealthOverviewResponseDTO,
    NodeHostMetricsDTO,
    ServiceHealthDTO,
)
from src.domain.ports.node_health_network_prober_port import (
    NodeHealthNetworkProberPort,
)


class NodeHealthOverviewHandler:
    """Orchestrates network probing and compiles standardized node health telemetry."""

    def __init__(
        self,
        prober_port: NodeHealthNetworkProberPort | None = None,
    ) -> None:
        self._prober = prober_port

    def handle(self) -> NodeHealthOverviewResponseDTO:
        """Execute active node health probes and construct response envelope with zero-fallback nullability."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-nodes-{uuid.uuid4().hex[:8]}"

        raw_nodes = self._prober.probe_all_nodes() if self._prober else []

        nodes: list[NodeDetailDTO] = []
        healthy_count = 0

        for r in raw_nodes:
            services = [
                ServiceHealthDTO(
                    name=s.get("name", ""),
                    port=s.get("port", 0),
                    protocol=s.get("protocol", "TCP"),
                    status=s.get("status", "DOWN"),
                    latency_ms=s.get("latency_ms"),
                    details=s.get("details"),
                )
                for s in r.get("services", [])
            ]

            raw_m = r.get("metrics", {})
            metrics = NodeHostMetricsDTO(
                cpu_pct=raw_m.get("cpu_pct"),
                memory_mb=raw_m.get("memory_mb"),
                connections_count=raw_m.get("connections_count"),
                vram_mb=raw_m.get("vram_mb"),
            )

            status = r.get("status", "OFFLINE")
            if status == "HEALTHY":
                healthy_count += 1

            nodes.append(
                NodeDetailDTO(
                    id=r.get("id", ""),
                    name=r.get("name", ""),
                    host=r.get("host", ""),
                    role=r.get("role", ""),
                    os=r.get("os"),
                    hardware=r.get("hardware"),
                    ping_ms=r.get("ping_ms"),
                    status=status,
                    services=services,
                    metrics=metrics,
                )
            )

        data = NodeHealthOverviewDataDTO(
            total_nodes=len(nodes),
            healthy_nodes=healthy_count,
            nodes=nodes,
        )

        return NodeHealthOverviewResponseDTO(
            status_code=200,
            success=True,
            message="Node health telemetry retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
