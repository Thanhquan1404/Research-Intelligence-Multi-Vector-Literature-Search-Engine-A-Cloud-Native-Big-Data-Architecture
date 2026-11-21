#!/usr/bin/env python3
"""Zero-parameter CLI runner for Rich Terminal UI storage capacity & node health monitor."""

from __future__ import annotations

import argparse
import datetime
import math
import sys
import time
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from rich.align import Align
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


class MockStorageTelemetryProvider:
    """Generates realistic enterprise storage and node telemetry for TUI visualization."""

    def __init__(self) -> None:
        self._start_time = time.time()

    def get_snapshot(self) -> dict:
        elapsed = time.time() - self._start_time
        # Subtle simulation variations
        wave = math.sin(elapsed / 5.0)

        raw_bytes = int(14_500_000_000 + wave * 500_000_000)  # ~14.5 GB
        raw_quota = 20_000_000_000  # 20 GB quota
        raw_pct = (raw_bytes / raw_quota) * 100.0

        parquet_bytes = int(420_000_000 + wave * 10_000_000)  # ~420 MB
        parquet_quota = 5_000_000_000  # 5 GB quota
        parquet_pct = (parquet_bytes / parquet_quota) * 100.0

        pg_emb_rows = int(3250 + (elapsed * 2) % 100)
        pg_emb_bytes = int(185_000_000 + wave * 5_000_000)  # ~185 MB
        pg_chk_rows = pg_emb_rows * 4
        pg_chk_bytes = int(480_000_000 + wave * 8_000_000)  # ~480 MB
        pg_idx_bytes = int(112_000_000 + wave * 2_000_000)  # ~112 MB

        vm_total_gb = 64.0
        vm_used_gb = 47.8 + (wave * 0.4)
        vm_free_gb = vm_total_gb - vm_used_gb
        vm_used_pct = (vm_used_gb / vm_total_gb) * 100.0

        local_staging_mb = 142.5 + (wave * 5.0)

        return {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_pdf": {
                "bytes": raw_bytes,
                "quota": raw_quota,
                "pct": raw_pct,
                "files": 3480,
            },
            "parquet_lake": {
                "bytes": parquet_bytes,
                "quota": parquet_quota,
                "pct": parquet_pct,
                "tables": 3480,
            },
            "pgvector": {
                "embeddings_rows": pg_emb_rows,
                "embeddings_bytes": pg_emb_bytes,
                "chunks_rows": pg_chk_rows,
                "chunks_bytes": pg_chk_bytes,
                "indexes_bytes": pg_idx_bytes,
                "total_bytes": pg_emb_bytes + pg_chk_bytes + pg_idx_bytes,
            },
            "vm_headroom": {
                "total_gb": vm_total_gb,
                "used_gb": vm_used_gb,
                "free_gb": vm_free_gb,
                "used_pct": vm_used_pct,
            },
            "local_staging": {
                "bytes_mb": local_staging_mb,
            },
            "nodes": [
                {
                    "name": "Node A (MacOS M3 Host)",
                    "host": "localhost",
                    "role": "Gateway & Ingestion",
                    "services": [
                        ("Nginx :8080", "UP", "green"),
                        ("FastAPI :8000", "UP", "green"),
                        ("Kafka :9092", "UP", "green"),
                    ],
                    "ping_ms": 0.1,
                    "status": "HEALTHY",
                },
                {
                    "name": "Node B (Ubuntu VM)",
                    "host": "100.124.35.38",
                    "role": "Storage & Database",
                    "services": [
                        ("MinIO :9000", "UP", "green"),
                        ("PostgreSQL :5432", "UP", "green"),
                        ("PgBouncer :6432", "UP", "green"),
                    ],
                    "ping_ms": 11.2 + abs(wave * 2.0),
                    "status": "HEALTHY",
                },
                {
                    "name": "Node C (Windows PC)",
                    "host": "100.110.42.27",
                    "role": "SPECTER2 GPU Inference",
                    "services": [
                        ("SPECTER2 TCP :9555", "UP", "green"),
                        ("CUDA Device", "ACTIVE", "green"),
                    ],
                    "ping_ms": 21.8 + abs(wave * 1.5),
                    "status": "HEALTHY",
                },
            ],
        }


def format_bytes(num_bytes: int | float) -> str:
    """Format bytes to human-readable string with units."""
    if num_bytes >= 1_000_000_000:
        return f"{num_bytes / 1_000_000_000:.2f} GB"
    if num_bytes >= 1_000_000:
        return f"{num_bytes / 1_000_000:.2f} MB"
    if num_bytes >= 1_000:
        return f"{num_bytes / 1_000:.2f} KB"
    return f"{num_bytes} B"


def render_progress_bar(pct: float, width: int = 24) -> Text:
    """Render a colored ASCII progress bar based on threshold rules."""
    filled_len = int(round(width * min(pct, 100.0) / 100.0))
    bar_str = "█" * filled_len + "░" * (width - filled_len)
    
    if pct >= 85.0:
        color = "bold red"
    elif pct >= 70.0:
        color = "bold yellow"
    else:
        color = "bold green"
    
    return Text(f"[{bar_str}] {pct:5.1f}%", style=color)


def make_storage_panel(data: dict) -> Panel:
    """Construct Rich table panel displaying MinIO S3 and PostgreSQL capacity."""
    raw = data["raw_pdf"]
    parquet = data["parquet_lake"]
    pg = data["pgvector"]
    vm = data["vm_headroom"]

    table = Table(box=None, expand=True, padding=(0, 1))
    table.add_column("Storage Domain", style="bold cyan", width=26)
    table.add_column("Consumed / Quota", style="bold", width=22)
    table.add_column("Capacity Utilization", width=34)
    table.add_column("Item Count / Notes", style="dim", width=24)

    # 1. Raw PDFs
    table.add_row(
        "MinIO: raw-arxiv-pdfs",
        f"{format_bytes(raw['bytes'])} / {format_bytes(raw['quota'])}",
        render_progress_bar(raw["pct"]),
        f"{raw['files']:,} PDF files",
    )

    # 2. Parquet Lake
    table.add_row(
        "MinIO: arxiv-parquet-lake",
        f"{format_bytes(parquet['bytes'])} / {format_bytes(parquet['quota'])}",
        render_progress_bar(parquet["pct"]),
        f"{parquet['tables']:,} IMRaD tables",
    )

    # 3. PostgreSQL Vector Tables
    table.add_row(
        "Postgres: Paper Embeddings",
        f"{format_bytes(pg['embeddings_bytes'])}",
        "[bold cyan]768-dim Vectors[/bold cyan]",
        f"{pg['embeddings_rows']:,} papers",
    )

    # 4. PostgreSQL Text Chunks
    table.add_row(
        "Postgres: Semantic Chunks",
        f"{format_bytes(pg['chunks_bytes'])}",
        "[dim]Methods & Body Text[/dim]",
        f"{pg['chunks_rows']:,} chunks",
    )

    # 5. HNSW & GIN Indexes
    table.add_row(
        "Postgres: Memory Indexes",
        f"{format_bytes(pg['indexes_bytes'])}",
        "[bold purple]11 HNSW & GIN Indexes[/bold purple]",
        "RAM Mapped",
    )

    # Separator
    table.add_section()

    # 6. VM Disk Headroom
    table.add_row(
        "[bold]Ubuntu VM Disk Headroom[/bold]",
        f"{vm['used_gb']:.1f} GB / {vm['total_gb']:.1f} GB",
        render_progress_bar(vm["used_pct"]),
        f"[bold green]{vm['free_gb']:.1f} GB available[/bold green]",
    )

    return Panel(
        table,
        title="[bold blue]💾 Lakehouse & Database Storage Capacity[/bold blue]",
        border_style="blue",
        padding=(1, 1),
    )


def make_nodes_panel(data: dict) -> Panel:
    """Construct Rich table panel showing the 3 distributed compute nodes."""
    table = Table(box=None, expand=True, padding=(0, 1))
    table.add_column("Compute Node", style="bold", width=26)
    table.add_column("Network Host", style="dim", width=18)
    table.add_column("Active Services", width=34)
    table.add_column("Latency", style="bold", justify="right", width=14)
    table.add_column("State", justify="center", width=12)

    for node in data["nodes"]:
        svc_texts = []
        for svc_name, svc_status, svc_color in node["services"]:
            svc_texts.append(f"[{svc_color}]●[/{svc_color}] {svc_name}")
        services_rendered = "  ".join(svc_texts)

        ping_text = f"{node['ping_ms']:.1f} ms"
        status_badge = "[bold green]OPERATIONAL[/bold green]"

        table.add_row(
            node["name"],
            node["host"],
            services_rendered,
            ping_text,
            status_badge,
        )

    return Panel(
        table,
        title="[bold cyan]🌐 Distributed Infrastructure Node Topology[/bold cyan]",
        border_style="cyan",
        padding=(1, 1),
    )


def make_alert_banner(data: dict) -> Panel | None:
    """Render warning or critical alert banner when thresholds are approached."""
    raw_pct = data["raw_pdf"]["pct"]
    vm_pct = data["vm_headroom"]["used_pct"]
    max_pct = max(raw_pct, vm_pct)

    if max_pct >= 85.0:
        msg = Text.assemble(
            ("CRITICAL STORAGE ALERT: ", "bold red"),
            (f"Storage capacity at {max_pct:.1f}%! Immediate sysusr purge required to prevent VM disk failure.\n", "white"),
            ("Action: Execute scripts/run_sysusr_purge.py --tier raw_pdfs to reclaim ~12 GB.", "bold yellow")
        )
        return Panel(Align.center(msg), border_style="bold red", style="on #2D1515")
    elif max_pct >= 70.0:
        msg = Text.assemble(
            ("STORAGE WARNING: ", "bold yellow"),
            (f"MinIO storage approaching capacity at {max_pct:.1f}%. Consider running sysusr prune soon.", "white")
        )
        return Panel(Align.center(msg), border_style="bold yellow")
    return None


def generate_layout(data: dict) -> Layout:
    """Compose full terminal screen layout."""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="alert", size=3 if make_alert_banner(data) else 0),
        Layout(name="storage", size=11),
        Layout(name="nodes", size=7),
        Layout(name="footer", size=2),
    )

    # Header
    title_text = Text.assemble(
        ("arXiv Distributed Intelligence Pipeline ", "bold white"),
        ("• Storage & Node Telemetry TUI ", "bold cyan"),
        ("[Mock Simulation Mode]", "bold yellow"),
    )
    time_text = Text(f"{data['timestamp']}  ", style="dim cyan")
    header_table = Table.grid(expand=True)
    header_table.add_column(justify="left")
    header_table.add_column(justify="right")
    header_table.add_row(title_text, time_text)
    layout["header"].update(Panel(header_table, style="bold white on #111C2E", border_style="#2A3B53"))

    # Alert (if threshold reached)
    banner = make_alert_banner(data)
    if banner:
        layout["alert"].update(banner)

    # Storage & Nodes
    layout["storage"].update(make_storage_panel(data))
    layout["nodes"].update(make_nodes_panel(data))

    # Footer
    footer_text = Text(
        "Press Ctrl+C to exit  •  Interactive Web UI: http://localhost:8080/  •  Sysusr Purge: python scripts/run_sysusr_purge.py",
        style="dim white",
    )
    layout["footer"].update(Align.center(footer_text))

    return layout


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for zero-parameter TUI execution."""
    parser = argparse.ArgumentParser(
        prog="run_storage_monitor.py",
        description=(
            "Zero-parameter Rich Terminal UI (TUI) for real-time monitoring of distributed "
            "storage capacity (MinIO S3 & PostgreSQL pgvector) and node mesh health."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python scripts/run_storage_monitor.py
  python scripts/run_storage_monitor.py --once
  python scripts/run_storage_monitor.py --refresh-hz 2.0
  python scripts/run_storage_monitor.py --help
""",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        default=False,
        help="Print a single snapshot and exit instead of live streaming.",
    )
    parser.add_argument(
        "--refresh-hz",
        type=float,
        default=1.0,
        help="Display refresh rate in Hertz (default: 1.0 Hz).",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        default=True,
        help="Run in mock telemetry mode (default: True).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    console = Console()
    provider = MockStorageTelemetryProvider()

    if args.once:
        data = provider.get_snapshot()
        console.print(make_storage_panel(data))
        console.print(make_nodes_panel(data))
        return 0

    sleep_sec = 1.0 / max(args.refresh_hz, 0.2)
    try:
        with Live(generate_layout(provider.get_snapshot()), console=console, refresh_per_second=int(args.refresh_hz * 2), screen=True) as live:
            while True:
                data = provider.get_snapshot()
                live.update(generate_layout(data))
                time.sleep(sleep_sec)
    except KeyboardInterrupt:
        console.print("\n[dim]Storage monitor stopped.[/dim]")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
