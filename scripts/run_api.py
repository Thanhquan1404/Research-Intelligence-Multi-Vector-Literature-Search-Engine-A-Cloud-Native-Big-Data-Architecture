#!/usr/bin/env python3
"""Zero-parameter CLI runner for the arXiv Multi-Vector Search FastAPI server."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Auto-re-exec into .venv if not already running inside it
_project_root = Path(__file__).resolve().parent.parent
_venv_python = _project_root / ".venv" / "bin" / "python"
if _venv_python.exists() and sys.prefix != str(_project_root / ".venv"):
    os.execv(str(_venv_python), [str(_venv_python), *sys.argv])

try:
    import environment_bootstrap  # Ensures project root & src/ are on sys.path
except ModuleNotFoundError:
    from scripts import environment_bootstrap
from rich.console import Console
from rich.panel import Panel


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for FastAPI server."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for the arXiv Multi-Vector Search FastAPI application. "
            "Starts Uvicorn ASGI server hosting the /api/v1/search/multi-vector endpoint."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/run_api.py\n"
            "  python scripts/run_api.py --port 8080\n"
            "  python scripts/run_api.py --host 0.0.0.0 --port 8000 --reload\n"
            "  python scripts/run_api.py --help\n"
        ),
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Server binding host (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=8000,
        help="Server binding port (default: 8000).",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        default=False,
        help="Enable auto-reload on code modifications.",
    )
    return parser


def main() -> int:
    """Start the Uvicorn FastAPI server."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    console.print(
        Panel(
            f"[bold cyan]arXiv Multi-Vector Search FastAPI REST Server[/bold cyan]\n"
            f"[dim]Clean Architecture API Subsystem • Uvicorn ASGI Server[/dim]\n\n"
            f"[bold]Host:[/bold] [green]{args.host}[/green]\n"
            f"[bold]Port:[/bold] [green]{args.port}[/green]\n"
            f"[bold]Interactive Docs:[/bold] [link=http://{args.host}:{args.port}/docs]http://{args.host}:{args.port}/docs[/link]\n"
            f"[bold]Endpoint:[/bold] [yellow]POST http://{args.host}:{args.port}/api/v1/search/multi-vector[/yellow]",
            border_style="cyan",
            title="🚀 Web API Server Startup",
        )
    )

    try:
        import uvicorn
        from configs.pipeline_dependency_injection_container import (
            PipelineDependencyInjectionContainer,
        )
        from src.api.FastApiApplicationFactory import create_fastapi_app

        container = PipelineDependencyInjectionContainer()
        app = create_fastapi_app(
            handler_provider=lambda: container.build_multi_vector_search_handler()
        )
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)
        return 0
    except ImportError as ie:
        console.print(f"[bold red]Import error:[/bold red] {ie}. Ensure uvicorn is installed.")
        return 1
    except Exception as e:
        console.print(f"[bold red]Server failure:[/bold red] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
