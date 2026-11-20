#!/usr/bin/env python3
"""Zero-parameter CLI runner for the standalone SPECTER2 TCP/UDP inference daemon."""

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
from src.infrastructure.adapters.specter2_tcp_model_inference_daemon import (
    Specter2TcpModelInferenceDaemon,
)


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for SPECTER2 daemon."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for the standalone SPECTER2 TCP/UDP inference daemon. "
            "Loads the transformer model once in an isolated process to eliminate "
            "PySpark executor JVM Out-Of-Memory (OOM) failures and enable remote GPU inference."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Adjust parameters in configs/specter_model_orchestration_config.py or .env:\n"
            "    SPECTER_MODE=tcp_daemon\n"
            "    SPECTER_HOST=0.0.0.0\n"
            "    SPECTER_PORT=9555\n"
            "    SPECTER_API_KEY=arxiv-specter2-secure-internal-key-14042005\n"
            "    SPECTER_DEVICE=auto   ('cuda', 'mps', or 'cpu')\n\n"
            "Examples:\n"
            "  python scripts/run_specter_daemon.py\n"
            "  python scripts/run_specter_daemon.py --protocol tcp --host 0.0.0.0 --port 9555\n"
            "  python scripts/run_specter_daemon.py --help\n"
        ),
    )
    parser.add_argument(
        "--protocol",
        choices=["tcp", "udp"],
        default=None,
        help="Transport protocol: 'tcp' (reliable, authenticated streaming) or 'udp' (legacy datagram). Default from config.",
    )
    parser.add_argument(
        "--host",
        "-H",
        type=str,
        default=None,
        help="Listening network address (default from config or 0.0.0.0).",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=None,
        help="Listening port override (default: 9555).",
    )
    parser.add_argument(
        "--api-key",
        "-k",
        type=str,
        default=None,
        help="Internal security API key override (rejects unauthorized TCP connections).",
    )
    return parser


def main() -> int:
    """Run standalone TCP or UDP daemon."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    config = SpecterModelOrchestrationConfig.from_env()

    protocol = (args.protocol or config.protocol or "tcp").lower()
    host = args.host or ("0.0.0.0" if protocol == "tcp" else config.host)
    port = args.port or config.port
    api_key = args.api_key if args.api_key is not None else config.api_key

    auth_display = f"[green]Active (Key: {api_key[:6]}...)[/green]" if api_key else "[yellow]Disabled (Open)[/yellow]"

    console.print(
        Panel(
            f"[bold magenta]SPECTER2 Isolated Model Inference Daemon ({protocol.upper()})[/bold magenta]\n"
            f"[dim]Binding on {host}:{port} • Device: {config.device} • Internal Auth: {auth_display}[/dim]\n"
            "[yellow]Serves 768-dim embeddings over network with zero local PySpark executor RAM load.[/yellow]",
            border_style="magenta",
        )
    )

    if protocol == "tcp":
        daemon = Specter2TcpModelInferenceDaemon(
            host=host,
            port=port,
            api_key=api_key,
            model_name=config.model_name,
            adapter_name=config.adapter_name,
            device=config.device,
            batch_size=config.batch_size,
        )
    else:
        daemon = Specter2ModelInferenceDaemon(
            host=host,
            port=port,
            model_name=config.model_name,
            adapter_name=config.adapter_name,
            device=config.device,
            buffer_size=config.buffer_size,
        )

    def _sig_handler(sig: int, frame: object) -> None:
        console.print(f"\n[bold yellow]Stopping SPECTER2 {protocol.upper()} daemon...[/bold yellow]")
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
