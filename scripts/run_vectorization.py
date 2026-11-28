#!/usr/bin/env python3
"""Zero-parameter CLI runner for arXiv paper vectorization and semantic chunking."""

from __future__ import annotations

import argparse
import sys
import time

import environment_bootstrap  # Ensures project root & src/ are on sys.path
from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)
from rich.console import Console
from rich.panel import Panel
from rich.table import Table


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser with comprehensive help documentation."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for arXiv paper vectorization, SPECTER2 embedding, "
            "and semantic chunking. Operates in local benchmark mode (reading from "
            "data/arxiv_processing) when MinIO/Postgres are disabled, or in live distributed "
            "mode when enabled in configs or .env."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Adjust parameters in configs/vectorization_orchestration_config.py or .env:\n"
            "    VECTORIZATION_LOCAL_BENCHMARK=true   (read from data/arxiv_processing)\n"
            "    VECTORIZATION_OUTPUT_MODE=console     (print Rich vector tables)\n"
            "    SPECTER_ADAPTER_MODE=in_process      (or 'tcp_daemon' / 'mock')\n"
            "    PGVECTOR_ENABLED=true                (persist to PostgreSQL)\n\n"
            "Examples:\n"
            "  python scripts/run_vectorization.py\n"
            "  python scripts/run_vectorization.py --limit 5\n"
            "  python scripts/run_vectorization.py --local-specter --reembed --limit 0\n"
            "  python scripts/run_vectorization.py --help\n"
        ),
    )
    parser.add_argument(
        "--limit",
        "-l",
        type=int,
        default=None,
        help="Optional override for maximum papers to vectorize (0 = unlimited).",
    )
    parser.add_argument(
        "--local-specter",
        action="store_true",
        help="Run SPECTER2 locally in-process for this invocation without altering .env.",
    )
    parser.add_argument(
        "--reembed",
        action="store_true",
        help="Force re-embedding even if papers already exist in PostgreSQL pgvector.",
    )
    return parser


def main() -> int:
    """Execute paper vectorization workflow."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    console.print(
        Panel(
            "[bold cyan]arXiv SPECTER2 Vectorization & Semantic Chunking Engine[/bold cyan]\n"
            "[dim]Clean Architecture • MinIO/Local Lake • PySpark ML Aligned • pgvector[/dim]",
            border_style="cyan",
        )
    )

    from dataclasses import replace

    container = PipelineDependencyInjectionContainer()
    if args.limit is not None:
        resolved_limit = None if args.limit <= 0 else args.limit
        container.vectorization_config = replace(
            container.vectorization_config, limit_papers=resolved_limit
        )
    if args.local_specter:
        container.specter_config = replace(
            container.specter_config, adapter_mode="in_process"
        )

    use_case = container.build_vectorization_use_case(
        on_progress=lambda current, total, aid: console.print(
            f"[dim]Vectorizing [{current}/{total}]: arXiv:{aid}[/dim]"
        ),
        force_reembed=bool(args.reembed),
    )

    start_time = time.perf_counter()
    summary = use_case.execute()
    total_duration = time.perf_counter() - start_time

    status = summary.get("status", "UNKNOWN")
    details = summary.get("details", {})
    papers_count = details.get("papers_vectorized", 0)
    chunks_count = details.get("total_chunks_created", 0)
    avg_latency = details.get("avg_paper_latency_ms", 0.0)

    # Render Summary Table
    table = Table(title="📊 Vectorization Execution Summary", header_style="bold green")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")

    table.add_row("Execution Status", f"[bold]{status}[/bold]")
    table.add_row("Papers Vectorized", str(papers_count))
    table.add_row("Total Semantic Chunks", str(chunks_count))
    table.add_row("Total Wall Time", f"{total_duration:.3f} s")
    table.add_row("Average Latency per Paper", f"{avg_latency:.2f} ms")
    if papers_count > 0:
        throughput = papers_count / total_duration
        table.add_row("Throughput", f"{throughput:.2f} papers/sec")

    console.print()
    console.print(table)
    return 0 if status == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
