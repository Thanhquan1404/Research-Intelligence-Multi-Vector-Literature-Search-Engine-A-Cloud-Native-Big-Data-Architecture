#!/usr/bin/env python3
"""Zero-parameter CLI runner for the standalone SPECTER2 UDP inference daemon."""

from __future__ import annotations

import argparse
import signal
import sys

import environment_bootstrap  # Ensures project root & src/ are on sys.path
from configs.specter_model_orchestration_config import (
    SpecterModelOrchestrationConfig,
)
from rich.console import Console
from rich.panel import Panel
from src.infrastructure.adapters.specter2_model_inference_daemon import (
    Specter2ModelInferenceDaemon,
)


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for SPECTER2 daemon."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for the standalone SPECTER2 UDP inference daemon. "
            "Loads the transformer model once in an isolated process to eliminate "
            "PySpark executor JVM Out-Of-Memory (OOM) failures."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Adjust parameters in configs/specter_model_orchestration_config.py or .env:\n"
            "    SPECTER_UDP_HOST=127.0.0.1\n"
            "    SPECTER_UDP_PORT=9555\n"
            "    SPECTER_DEVICE=auto   ('mps', 'cuda', or 'cpu')\n\n"
            "Examples:\n"
            "  python scripts/run_specter_daemon.py\n"
            "  python scripts/run_specter_daemon.py --port 9555\n"
            "  python scripts/run_specter_daemon.py --help\n"
        ),
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=None,
        help="Optional override for UDP listening port (default: 9555).",
    )
    return parser


def main() -> int:
    """Run standalone UDP daemon."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    config = SpecterModelOrchestrationConfig.from_env()
    port = args.port or config.udp_port

    console.print(
        Panel(
            f"[bold magenta]SPECTER2 Isolated UDP Model Daemon[/bold magenta]\n"
            f"[dim]Binding on {config.udp_host}:{port} • Device: {config.device}[/dim]\n"
            "[yellow]Isolates PyTorch GPU/RAM memory from Spark JVM to eliminate executor OOM.[/yellow]",
            border_style="magenta",
        )
    )

    daemon = Specter2ModelInferenceDaemon(
        host=config.udp_host,
        port=port,
        model_name=config.model_name,
        adapter_name=config.adapter_name,
        device=config.device,
        buffer_size=config.udp_buffer_size,
    )

    def _sig_handler(sig: int, frame: object) -> None:
        console.print("\n[bold yellow]Stopping SPECTER2 UDP daemon...[/bold yellow]")
        daemon.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _sig_handler)
    signal.signal(signal.SIGTERM, _sig_handler)

    try:
        daemon.start()
    except Exception as e:
        console.print(f"[bold red]Daemon encountered error:[/bold red] {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
