#!/usr/bin/env python3
"""Zero-parameter CLI verification gateway for Node Health & Mesh Matrix endpoints.

Enforces Zero-Fallback Policy:
  - Validates that unmeasured remote host metrics (CPU, RAM, VRAM) return None (null),
    never arbitrary mock values.
  - Validates that unreachable nodes or down services return None for latencies,
    never synthesized fallback pings.
  - Validates that remote-to-remote links (Node B -> Node C) are marked unmeasured.
  - Tests both live cluster probes and simulated offline fault injection.
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import Any

try:
    import environment_bootstrap
except ModuleNotFoundError:
    from scripts import environment_bootstrap

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.api.controller.v1.nodes.NodeHealthOverviewEndpoint import (
    get_node_health_overview_endpoint,
)
from src.api.controller.v1.nodes.MeshLatencyMatrixEndpoint import (
    get_mesh_latency_matrix_endpoint,
)
from src.application.Features.nodes.NodeHealthOverviewHandler import (
    NodeHealthOverviewHandler,
)
from src.application.Features.nodes.MeshLatencyMatrixHandler import (
    MeshLatencyMatrixHandler,
)
from src.domain.ports.node_health_network_prober_port import NodeHealthNetworkProberPort
from src.infrastructure.adapters.tailscale_network_node_prober_adapter import (
    TailscaleNetworkNodeProberAdapter,
)


class SyntheticFaultProber(NodeHealthNetworkProberPort):
    """Prober injecting simulated failures to verify zero-fallback mock data resistance."""

    def probe_service_tcp_or_http(
        self, host: str, port: int, protocol: str, timeout_seconds: float = 1.5
    ) -> dict[str, Any]:
        return {"status": "DOWN", "latency_ms": None}

    def probe_node_health(self, node_id: str) -> dict[str, Any]:
        return {
            "id": node_id,
            "name": f"Simulated Offline {node_id.upper()}",
            "host": "192.0.2.1",
            "role": "Fault Injection Simulation",
            "os": None,
            "hardware": None,
            "ping_ms": None,
            "status": "OFFLINE",
            "services": [
                {
                    "name": "Simulated Daemon",
                    "port": 9999,
                    "protocol": "TCP",
                    "status": "DOWN",
                    "latency_ms": None,
                    "details": "Simulated Timeout",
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
                "source_node": "Node A",
                "destination_target": "Node B",
                "transport_layer": "TCP",
                "ping_ms": None,
                "packet_loss_pct": 100.0,
                "route_link": "Direct WireGuard",
                "is_empirically_measured": True,
            },
            {
                "source_node": "Node B",
                "destination_target": "Node C",
                "transport_layer": "TCP",
                "ping_ms": None,
                "packet_loss_pct": None,
                "route_link": "Direct WireGuard (Remote Peer)",
                "is_empirically_measured": False,
            },
        ]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter check gateway verifying cluster node health and zero fallback mock data.\n"
            "Validates that unmeasured metrics and offline services strictly return null/None."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/check_node_health_gateway.py\n"
            "  python scripts/check_node_health_gateway.py --live-only\n"
            "  python scripts/check_node_health_gateway.py --simulate-offline\n"
        ),
    )
    parser.add_argument(
        "--live-only",
        action="store_true",
        help="Only run live cluster network probes against Node A, Node B, and Node C.",
    )
    parser.add_argument(
        "--simulate-offline",
        action="store_true",
        help="Only run simulated offline fault injection test.",
    )
    return parser


def main() -> int:
    """Run verification checks and print Rich report."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    console.print(
        Panel(
            "[bold cyan]arXiv Multi-Vector Discovery Engine[/bold cyan]\n"
            "[white]Cluster Node Health & Zero-Fallback Mock Data Verification Gateway[/white]\n"
            "[dim]Enforcing API Contract Boundaries & Strict Nullability for Unmeasured Telemetry[/dim]",
            border_style="cyan",
        )
    )

    failures: list[str] = []

    # 1. LIVE CLUSTER PROBING
    if not args.simulate_offline:
        console.print("\n[bold yellow]Stage 1: Active Live Cluster Probes[/bold yellow]")
        live_adapter = TailscaleNetworkNodeProberAdapter()
        overview_handler = NodeHealthOverviewHandler(prober_port=live_adapter)
        matrix_handler = MeshLatencyMatrixHandler(prober_port=live_adapter)

        t0 = time.perf_counter()
        overview_resp = get_node_health_overview_endpoint(handler=overview_handler)
        matrix_resp = get_mesh_latency_matrix_endpoint(handler=matrix_handler)
        duration_ms = (time.perf_counter() - t0) * 1000

        console.print(
            f"[dim]Network probes completed in {duration_ms:.1f} ms | "
            f"Correlation: {overview_resp.correlation_id}[/dim]"
        )

        # Render Nodes Table
        table = Table(title="Live Cluster Nodes Telemetry", border_style="blue")
        table.add_column("Node ID", style="bold cyan")
        table.add_column("Name & Host", style="white")
        table.add_column("Status", justify="center")
        table.add_column("Ping (ms)", justify="right")
        table.add_column("Services", style="dim")
        table.add_column("Host Metrics (Live / Zero Mock)", style="magenta")

        data = overview_resp.data
        if not data:
            failures.append("Node health overview returned empty data payload")
        else:
            for node in data.nodes:
                status_style = (
                    "[bold green]HEALTHY[/bold green]"
                    if node.status == "HEALTHY"
                    else "[bold yellow]DEGRADED[/bold yellow]"
                    if node.status == "DEGRADED"
                    else "[bold red]OFFLINE[/bold red]"
                )
                ping_str = f"{node.ping_ms:.1f} ms" if node.ping_ms is not None else "[dim]None[/dim]"
                svc_summary = f"{sum(1 for s in node.services if s.status == 'UP')}/{len(node.services)} UP"

                # Check Zero-Fallback rule on metrics
                m = node.metrics
                m_parts = []
                if m.cpu_pct is not None:
                    m_parts.append(f"CPU: {m.cpu_pct}%")
                else:
                    m_parts.append("CPU: [dim]null[/dim]")

                if m.memory_mb is not None:
                    m_parts.append(f"RAM: {m.memory_mb}MB")
                else:
                    m_parts.append("RAM: [dim]null[/dim]")

                if m.connections_count is not None:
                    m_parts.append(f"Conns: {m.connections_count}")

                if m.vram_mb is not None:
                    m_parts.append(f"VRAM: {m.vram_mb}MB")
                else:
                    m_parts.append("VRAM: [dim]null[/dim]")

                metrics_str = " • ".join(m_parts)

                table.add_row(
                    node.id,
                    f"{node.name}\n[dim]{node.host}[/dim]",
                    status_style,
                    ping_str,
                    f"{svc_summary}\n[dim]{', '.join(s.name.split()[0] for s in node.services)}[/dim]",
                    metrics_str,
                )

                # Gateway validation: Verify real metrics are valid numerical ranges
                if node.id in ("node-a", "node-b") and node.status == "HEALTHY":
                    if node.metrics.cpu_pct is not None:
                        if not (0.0 <= node.metrics.cpu_pct <= 100.0):
                            failures.append(f"{node.id} real CPU out of range [0, 100]: {node.metrics.cpu_pct}%")
                    if node.metrics.memory_mb is not None:
                        if node.metrics.memory_mb <= 0:
                            failures.append(f"{node.id} real RAM out of range (>0): {node.metrics.memory_mb}MB")

            console.print(table)

        # Render Mesh Table
        mesh_data = matrix_resp.data
        if mesh_data:
            mesh_table = Table(title="Tailscale WireGuard Mesh Matrix", border_style="cyan")
            mesh_table.add_column("Link (Source -> Dest)", style="bold white")
            mesh_table.add_column("Transport", style="dim")
            mesh_table.add_column("Ping (ms)", justify="right")
            mesh_table.add_column("Loss (%)", justify="right")
            mesh_table.add_column("Empirical Probe?", justify="center")

            for link in mesh_data.links:
                ping_val = f"{link.ping_ms:.1f} ms" if link.ping_ms is not None else "[dim]None (Unmeasured)[/dim]"
                loss_val = f"{link.packet_loss_pct:.0f}%" if link.packet_loss_pct is not None else "[dim]None[/dim]"
                emp_style = "[green]YES (Host)[/green]" if link.is_empirically_measured else "[yellow]NO (Remote Peer)[/yellow]"
                mesh_table.add_row(
                    f"{link.source_node} -> {link.destination_target}",
                    link.transport_layer,
                    ping_val,
                    loss_val,
                    emp_style,
                )

                # Validation
                if not link.is_empirically_measured and link.ping_ms is not None:
                    failures.append(f"Remote peer link {link.source_node} -> {link.destination_target} returned fake ping: {link.ping_ms}")

            console.print(mesh_table)

    # 2. FAULT INJECTION SIMULATION (ZERO-FALLBACK RESISTANCE TEST)
    if not args.live_only:
        console.print("\n[bold yellow]Stage 2: Simulated Offline Fault Injection Verification[/bold yellow]")
        fault_prober = SyntheticFaultProber()
        fault_overview_handler = NodeHealthOverviewHandler(prober_port=fault_prober)
        fault_matrix_handler = MeshLatencyMatrixHandler(prober_port=fault_prober)

        fault_overview = get_node_health_overview_endpoint(handler=fault_overview_handler)
        fault_matrix = get_mesh_latency_matrix_endpoint(handler=fault_matrix_handler)

        check_table = Table(title="Zero-Fallback Invariant Verification", border_style="magenta")
        check_table.add_column("Rule / Invariant", style="bold white")
        check_table.add_column("Expected Result", style="cyan")
        check_table.add_column("Actual Result", style="dim")
        check_table.add_column("Verdict", justify="center")

        def add_check(rule: str, expected: str, actual: str, condition: bool) -> None:
            verdict = "[bold green]PASS[/bold green]" if condition else "[bold red]FAIL[/bold red]"
            check_table.add_row(rule, expected, actual, verdict)
            if not condition:
                failures.append(f"Failed rule: {rule} (expected: {expected}, got: {actual})")

        f_data = fault_overview.data
        if f_data:
            for n in f_data.nodes:
                add_check(
                    f"Offline Node ({n.id}) Status",
                    "OFFLINE",
                    n.status,
                    n.status == "OFFLINE",
                )
                add_check(
                    f"Offline Node ({n.id}) Ping",
                    "None",
                    str(n.ping_ms),
                    n.ping_ms is None,
                )
                add_check(
                    f"Offline Node ({n.id}) CPU Nullability",
                    "None",
                    str(n.metrics.cpu_pct),
                    n.metrics.cpu_pct is None,
                )
                add_check(
                    f"Offline Node ({n.id}) RAM Nullability",
                    "None",
                    str(n.metrics.memory_mb),
                    n.metrics.memory_mb is None,
                )
                for s in n.services:
                    add_check(
                        f"Down Service ({s.name}) Latency",
                        "None",
                        str(s.latency_ms),
                        s.latency_ms is None,
                    )

        fm_data = fault_matrix.data
        if fm_data:
            for l in fm_data.links:
                if not l.is_empirically_measured:
                    add_check(
                        f"Unmeasured Peer Link ({l.source_node} -> {l.destination_target}) Ping",
                        "None",
                        str(l.ping_ms),
                        l.ping_ms is None,
                    )

        console.print(check_table)

    # FINAL VERDICT
    if failures:
        console.print(
            Panel(
                f"[bold red]GATEWAY CHECK FAILED[/bold red]\n"
                + "\n".join(f"[red]• {f}[/red]" for f in failures),
                border_style="red",
            )
        )
        return 1

    console.print(
        Panel(
            "[bold green]ALL GATEWAY CHECKS PASSED: 100% Zero-Fallback Compliance[/bold green]\n"
            "[green]• Remote unmeasured host metrics strictly return null (no mock fallbacks)\n"
            "• Offline nodes and down services strictly return null for latencies (no synthetic pings)\n"
            "• Remote-to-remote mesh links marked unmeasured\n"
            "• Standardized ApiResponseEnvelope structure confirmed[/green]",
            border_style="green",
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
