#!/usr/bin/env python3
"""Zero-parameter CLI runner for arXiv Multi-Vector Search with Rich TUI visualization."""

from __future__ import annotations

import argparse
import sys
import time

try:
    import environment_bootstrap  # Ensures project root & src/ are on sys.path
except ModuleNotFoundError:
    from scripts import environment_bootstrap
from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser with comprehensive documentation."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for arXiv Multi-Vector Search, Weighted Reciprocal "
            "Rank Fusion (RRF), Dynamic Candidate Quotas, and Cross-Encoder Reranking. "
            "Operates by default in local benchmark mode against data/arxiv_processing (10-30 "
            "papers, zero OOM risk) or connects to PostgreSQL pgvector when enabled."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Adjust parameters in configs/multi_vector_search_config.py or .env:\n"
            "    SEARCH_WEIGHT_ABSTRACT=0.4          (Dense abstract branch weight)\n"
            "    SEARCH_WEIGHT_METHODS=0.6           (Dense method branch weight)\n"
            "    SEARCH_RRF_K=60                     (Rank smoothing constant)\n"
            "    SEARCH_QUOTA_DENSE_NORMAL=30        (Dense candidate quota)\n"
            "    SEARCH_QUOTA_SPARSE_NORMAL=10       (Sparse BM25 quota)\n"
            "    CROSS_ENCODER_MODEL_NAME=...        (ms-marco-MiniLM-L6-v2)\n\n"
            "Examples:\n"
            "  python scripts/run_search.py\n"
            "  python scripts/run_search.py --query 'deep learning attention transformers'\n"
            "  python scripts/run_search.py -q 'neural architecture search' -k 3\n"
            "  python scripts/run_search.py --high-load\n"
            "  python scripts/run_search.py --help\n"
        ),
    )
    parser.add_argument(
        "--query",
        "-q",
        type=str,
        default=None,
        help="Optional search query override (default from configs or .env).",
    )
    parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=None,
        help="Maximum number of top reranked papers to display (default: 5).",
    )
    parser.add_argument(
        "--local",
        action="store_true",
        default=False,
        help="Force search against local data/arxiv_processing lake without PostgreSQL.",
    )
    parser.add_argument(
        "--high-load",
        action="store_true",
        default=False,
        help="Force high-load / eco candidate quota tier (15 dense + 5 sparse).",
    )
    return parser


def main() -> int:
    """Execute multi-vector search workflow and render Rich TUI."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console(width=120)
    container = PipelineDependencyInjectionContainer()
    config = container.search_config

    query_str = args.query or config.default_query
    top_k = args.top_k or config.default_top_k
    force_local = args.local or (config.data_source == "local_filesystem")

    # Header Panel
    mode_label = (
        "[yellow]Local Filesystem Lake (data/arxiv_processing)[/yellow]"
        if force_local or not container.pgvector_config.enabled
        else "[green]PostgreSQL pgvector (HNSW <=> & GIN FTS)[/green]"
    )
    quota_label = (
        "[red]High-Load / Eco Tier (15 Dense + 5 Sparse)[/red]"
        if args.high_load
        else "[cyan]Normal Tier (30 Dense + 10 Sparse)[/cyan]"
    )

    console.print(
        Panel(
            f"[bold cyan]arXiv Multi-Vector Scientific Literature Search Engine[/bold cyan]\n"
            f"[dim]SPECTER2 (768-dim) • Weighted RRF (0.4/0.6) • ms-marco-MiniLM-L6-v2 Reranker[/dim]\n\n"
            f"[bold]Active Query:[/bold] [italic white]\"{query_str}\"[/italic white]\n"
            f"[bold]Data Source:[/bold] {mode_label}\n"
            f"[bold]Quota Policy:[/bold] {quota_label}",
            border_style="cyan",
            title="🔍 Search Execution Telemetry",
        )
    )

    # Build Handler
    handler = container.build_multi_vector_search_handler(force_local=force_local)
    request_dto = MultiVectorSearchRequestDTO(
        query=query_str,
        top_k=top_k,
        force_high_load=args.high_load,
    )

    with console.status("[bold green]Executing multi-stage search & deep reranking...[/bold green]"):
        try:
            response = handler.handle(request_dto)
        except Exception as e:
            console.print(f"[bold red]Search execution failed:[/bold red] {e}")
            return 1

    # Render Results Table
    table = Table(
        title=f"🏆 Top-{response.top_k} Reranked Research Papers (Evaluated {response.candidates_evaluated} Candidates)",
        header_style="bold magenta",
        border_style="blue",
    )
    table.add_column("Rank", justify="center", style="bold yellow", width=6)
    table.add_column("arXiv ID", style="cyan", width=14)
    table.add_column("Title & Summary", style="white", min_width=55)
    table.add_column("Dense RRF", justify="right", style="green", width=11)
    table.add_column("Sparse", justify="right", style="dim", width=8)
    table.add_column("Cross-Encoder", justify="right", style="bold magenta", width=14)

    for item in response.results:
        rrf_str = f"{item.dense_rrf_score:.4f}" if item.dense_rrf_score > 0 else "-"
        sparse_str = f"#{item.sparse_rank}" if item.sparse_rank is not None else "-"
        ce_str = f"{item.cross_encoder_score:+.4f}"

        # Clean snippet display
        clean_title = " ".join(item.title.split())
        clean_snippet = " ".join(item.abstract_snippet.split())
        if len(clean_snippet) > 100:
            clean_snippet = clean_snippet[:97] + "..."
        snippet_display = f"[bold]{clean_title}[/bold]\n[dim]{clean_snippet}[/dim]"

        table.add_row(
            f"#{item.final_rank}",
            item.arxiv_id,
            snippet_display,
            rrf_str,
            sparse_str,
            ce_str,
        )

    console.print(table)

    # Render Stage-by-Stage Latency Breakdown Table
    timing_table = Table(
        title="⏱️ Multi-Vector Pipeline Latency Breakdown",
        header_style="bold cyan",
        border_style="dim",
    )
    timing_table.add_column("Pipeline Stage", style="bold")
    timing_table.add_column("Duration (ms)", justify="right", style="green")

    for stage, ms in response.timings_ms.items():
        timing_table.add_row(stage.replace("_", " ").title(), f"{ms:.2f} ms")

    console.print(timing_table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
