"""Domain port interface for probing network nodes, service health, and mesh latency."""

from __future__ import annotations

from typing import Any, Protocol


class NodeHealthNetworkProberPort(Protocol):
    """Protocol for active network probing of compute nodes and hosted services."""

    def probe_service_tcp_or_http(
        self, host: str, port: int, protocol: str, timeout_seconds: float = 2.0
    ) -> dict[str, Any]:
        """Probe an individual network service via TCP or HTTP and return status and latency."""
        ...

    def probe_node_health(self, node_id: str) -> dict[str, Any]:
        """Execute active probe against all services on a node and return its aggregated status."""
        ...

    def probe_all_nodes(self) -> list[dict[str, Any]]:
        """Probe all configured cluster nodes and return detailed health records."""
        ...

    def probe_mesh_latency_matrix(self) -> list[dict[str, Any]]:
        """Measure roundtrip latencies across all observable Tailscale mesh links."""
        ...
