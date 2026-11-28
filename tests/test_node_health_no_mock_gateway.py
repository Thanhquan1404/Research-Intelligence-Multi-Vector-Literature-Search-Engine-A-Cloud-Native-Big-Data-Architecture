"""Zero-fallback check gateway and unit tests for Node Health & Mesh Matrix endpoints.

Strictly verifies that:
1. Unmeasured host metrics (cpu_pct, memory_mb, vram_mb) return None, NEVER fallback mock numbers.
2. Offline nodes and DOWN services return status='OFFLINE'/'DOWN' and ping_ms=None, NEVER fake pings.
3. Remote peer links (Node B -> Node C) return is_empirically_measured=False and ping_ms=None.
4. Response payload adheres to the standardized ApiResponseEnvelope contract.
"""

from __future__ import annotations

import unittest
from typing import Any

from src.api.controller.v1.nodes.NodeHealthOverviewEndpoint import (
    get_node_health_overview_endpoint,
)
from src.api.controller.v1.nodes.MeshLatencyMatrixEndpoint import (
    get_mesh_latency_matrix_endpoint,
)
from src.application.DTO.nodes.NodeHealthOverviewResponseDTO import (
    NodeDetailDTO,
    NodeHealthOverviewResponseDTO,
    NodeHostMetricsDTO,
    ServiceHealthDTO,
)
from src.application.DTO.nodes.MeshLatencyMatrixResponseDTO import (
    MeshLatencyMatrixResponseDTO,
    MeshLinkItemDTO,
)
from src.application.Features.nodes.NodeHealthOverviewHandler import (
    NodeHealthOverviewHandler,
)
from src.application.Features.nodes.MeshLatencyMatrixHandler import (
    MeshLatencyMatrixHandler,
)
from src.domain.ports.node_health_network_prober_port import NodeHealthNetworkProberPort


class MockOfflineProber(NodeHealthNetworkProberPort):
    """Prober simulating completely offline/unreachable remote machines."""

    def probe_service_tcp_or_http(
        self, host: str, port: int, protocol: str, timeout_seconds: float = 1.5
    ) -> dict[str, Any]:
        return {"status": "DOWN", "latency_ms": None}

    def probe_node_health(self, node_id: str) -> dict[str, Any]:
        if node_id == "node-a":
            return {
                "id": "node-a",
                "name": "Node A — macOS M3 Host",
                "host": "localhost",
                "role": "Client Gateway & Ingestion Orchestration",
                "os": "macOS Darwin (arm64)",
                "hardware": "8-core CPU • 16.0 GB Unified RAM",
                "ping_ms": 0.1,
                "status": "HEALTHY",
                "services": [
                    {
                        "name": "FastAPI Search Engine",
                        "port": 8000,
                        "protocol": "HTTP",
                        "status": "UP",
                        "latency_ms": 0.5,
                        "details": "Uvicorn ASGI",
                    }
                ],
                "metrics": {
                    "cpu_pct": None,
                    "memory_mb": None,
                    "connections_count": 4,
                    "vram_mb": None,
                },
            }
        elif node_id == "node-b":
            return {
                "id": "node-b",
                "name": "Node B — Ubuntu Linux VM",
                "host": "100.124.35.38",
                "role": "Centralized Storage & Database Lakehouse",
                "os": "Ubuntu 24.04 LTS (UTM aarch64)",
                "hardware": "4 vCPU • 8 GB RAM • 64 GB Virtual NVMe (Configured)",
                "ping_ms": None,
                "status": "OFFLINE",
                "services": [
                    {
                        "name": "MinIO S3 Object Lake",
                        "port": 9000,
                        "protocol": "S3",
                        "status": "DOWN",
                        "latency_ms": None,
                        "details": "Buckets: raw-arxiv-pdfs, arxiv-parquet-lake",
                    },
                    {
                        "name": "PostgreSQL 17.12 (pgvector)",
                        "port": 5432,
                        "protocol": "SQL",
                        "status": "DOWN",
                        "latency_ms": None,
                        "details": "vector 0.8.7",
                    },
                ],
                "metrics": {
                    "cpu_pct": None,
                    "memory_mb": None,
                    "connections_count": None,
                    "vram_mb": None,
                },
            }
        else:
            return {
                "id": "node-c",
                "name": "Node C — Windows Dedicated Machine",
                "host": "100.110.42.27",
                "role": "SPECTER2 768-dim Embedding Inference Server",
                "os": "Windows 11 Pro 64-bit",
                "hardware": "NVIDIA GeForce RTX 4070 (12 GB VRAM)",
                "ping_ms": None,
                "status": "OFFLINE",
                "services": [
                    {
                        "name": "SPECTER2 TCP Model Daemon",
                        "port": 9555,
                        "protocol": "TCP",
                        "status": "DOWN",
                        "latency_ms": None,
                        "details": "Internal Security Gate",
                    }
                ],
                "metrics": {
                    "cpu_pct": None,
                    "memory_mb": None,
                    "connections_count": None,
                    "vram_mb": None,
                },
            }

    def probe_all_nodes(self) -> list[dict[str, Any]]:
        return [
            self.probe_node_health("node-a"),
            self.probe_node_health("node-b"),
            self.probe_node_health("node-c"),
        ]

    def probe_mesh_latency_matrix(self) -> list[dict[str, Any]]:
        return [
            {
                "source_node": "Node A (Mac M3)",
                "destination_target": "Node B (Ubuntu VM 100.124.35.38)",
                "transport_layer": "TCP / 9000 & 6432",
                "ping_ms": None,
                "packet_loss_pct": 100.0,
                "route_link": "Direct WireGuard",
                "is_empirically_measured": True,
            },
            {
                "source_node": "Node A (Mac M3)",
                "destination_target": "Node C (Windows GPU 100.110.42.27)",
                "transport_layer": "TCP / 9555",
                "ping_ms": None,
                "packet_loss_pct": 100.0,
                "route_link": "Direct WireGuard",
                "is_empirically_measured": True,
            },
            {
                "source_node": "Node B (Ubuntu VM)",
                "destination_target": "Node C (Windows GPU 100.110.42.27)",
                "transport_layer": "TCP / 9555",
                "ping_ms": None,
                "packet_loss_pct": None,
                "route_link": "Direct WireGuard (Remote Peer)",
                "is_empirically_measured": False,
            },
        ]


class NodeHealthZeroFallbackGatewayTests(unittest.TestCase):
    """Zero-fallback gateway test suite enforcing contract purity."""

    def test_dto_defaults_have_zero_mock_fallbacks(self) -> None:
        """Verify DTO schemas do not contain hardcoded mock defaults for dynamic metrics."""
        metrics = NodeHostMetricsDTO()
        self.assertIsNone(metrics.cpu_pct, "cpu_pct must default to None, not a mock percentage")
        self.assertIsNone(metrics.memory_mb, "memory_mb must default to None, not a mock MB count")
        self.assertIsNone(metrics.connections_count, "connections_count must default to None")
        self.assertIsNone(metrics.vram_mb, "vram_mb must default to None, not a mock VRAM count")

        svc = ServiceHealthDTO(name="Test", port=1234, protocol="TCP", status="DOWN")
        self.assertIsNone(svc.latency_ms, "latency_ms must default to None on DOWN services")

        node = NodeDetailDTO(
            id="test-node",
            name="Test Node",
            host="1.2.3.4",
            role="Test",
            status="OFFLINE",
        )
        self.assertIsNone(node.ping_ms, "ping_ms must default to None, not a mock ping")

        link = MeshLinkItemDTO(
            source_node="Node A",
            destination_target="Node B",
            transport_layer="TCP",
            route_link="Direct WireGuard",
            is_empirically_measured=False,
        )
        self.assertIsNone(link.ping_ms, "ping_ms must default to None on unmeasured links")
        self.assertIsNone(link.packet_loss_pct, "packet_loss_pct must default to None on unmeasured links")

    def test_offline_nodes_strictly_report_none_for_unmeasured_and_pings(self) -> None:
        """When nodes are offline, verify handler produces zero fallback mock data."""
        handler = NodeHealthOverviewHandler(prober_port=MockOfflineProber())
        response: NodeHealthOverviewResponseDTO = handler.handle()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.success)
        self.assertIsNotNone(response.data)

        data = response.data
        self.assertEqual(data.total_nodes, 3)
        self.assertEqual(data.healthy_nodes, 1)

        node_map = {n.id: n for n in data.nodes}
        self.assertIn("node-b", node_map)
        node_b = node_map["node-b"]
        self.assertEqual(node_b.status, "OFFLINE")
        self.assertIsNone(node_b.ping_ms, "Offline Node B must have ping_ms=None")
        self.assertIsNone(node_b.metrics.cpu_pct, "Offline Node B cpu_pct must be None")
        self.assertIsNone(node_b.metrics.memory_mb, "Offline Node B memory_mb must be None")
        self.assertIsNone(node_b.metrics.connections_count, "Offline Node B connections_count must be None")

        for svc in node_b.services:
            self.assertEqual(svc.status, "DOWN")
            self.assertIsNone(svc.latency_ms, f"DOWN service {svc.name} must have latency_ms=None")

        node_c = node_map["node-c"]
        self.assertEqual(node_c.status, "OFFLINE")
        self.assertIsNone(node_c.ping_ms)
        self.assertIsNone(node_c.metrics.vram_mb, "Offline Node C vram_mb must be None")

    def test_mesh_matrix_preserves_unmeasured_remote_peers(self) -> None:
        """Verify remote-to-remote links are marked unmeasured and have ping_ms=None."""
        handler = MeshLatencyMatrixHandler(prober_port=MockOfflineProber())
        response: MeshLatencyMatrixResponseDTO = handler.handle()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.success)
        self.assertIsNotNone(response.data)

        links = response.data.links
        self.assertEqual(len(links), 3)

        remote_peer_link = next(
            l for l in links if "Node B" in l.source_node and "Node C" in l.destination_target
        )
        self.assertFalse(
            remote_peer_link.is_empirically_measured,
            "Node B -> Node C must be marked is_empirically_measured=False",
        )
        self.assertIsNone(
            remote_peer_link.ping_ms,
            "Node B -> Node C ping_ms must be None without remote host agent",
        )
        self.assertIsNone(
            remote_peer_link.packet_loss_pct,
            "Node B -> Node C packet_loss_pct must be None",
        )

    def test_endpoint_dependency_injection_execution(self) -> None:
        """Verify FastAPI endpoint functions execute correctly with handler DI."""
        handler_overview = NodeHealthOverviewHandler(prober_port=MockOfflineProber())
        handler_matrix = MeshLatencyMatrixHandler(prober_port=MockOfflineProber())

        res_overview = get_node_health_overview_endpoint(handler=handler_overview)
        self.assertEqual(res_overview.status_code, 200)
        self.assertTrue(res_overview.success)
        self.assertIn("Node health telemetry retrieved", res_overview.message)

        res_matrix = get_mesh_latency_matrix_endpoint(handler=handler_matrix)
        self.assertEqual(res_matrix.status_code, 200)
        self.assertTrue(res_matrix.success)
        self.assertIn("mesh latency matrix retrieved", res_matrix.message.lower())


if __name__ == "__main__":
    unittest.main()
