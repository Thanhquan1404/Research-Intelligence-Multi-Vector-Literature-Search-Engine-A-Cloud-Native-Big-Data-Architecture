#!/usr/bin/env python3
"""Zero-parameter CLI runner for princeton-nlp/LitSearch 10k ingestion & Recall@K evaluation."""

from __future__ import annotations

import argparse
import sys

try:
    import environment_bootstrap  # Ensures project root & src/ are on sys.path
except ModuleNotFoundError:
    from scripts import environment_bootstrap

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser with comprehensive help documentation."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter runner for Priority 1 princeton-nlp/LitSearch benchmarking. "
            "Generates benchmark/LitSearch/golden_dataset.json (597 queries), streams 10,000 "
            "corpus_clean papers (574 gold + 9,426 distractors) into MinIO Parquet Lake & "
            "PostgreSQL pgvector in Burn mode, evaluates Recall@5/10/25/50/100, and outputs "
            "benchmark/LitSearch/evaluation_report.json."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Uses .env for MinIO (MINIO_ENDPOINT), pgvector (PGVECTOR_HOST/PORT), and "
            "SPECTER2 (SPECTER_HOST/PORT).\n\n"
            "Examples:\n"
            "  python scripts/run_litsearch_benchmark.py\n"
            "  python scripts/run_litsearch_benchmark.py --stage golden\n"
            "  python scripts/run_litsearch_benchmark.py --max-papers 10000\n"
            "  python scripts/run_litsearch_benchmark.py --stage evaluate\n"
            "  python scripts/run_litsearch_benchmark.py --help\n"
        ),
    )
    parser.add_argument(
        "--stage",
        choices=["all", "golden", "ingest", "evaluate"],
        default="all",
        help="Pipeline benchmark stage to execute (default: all).",
    )
    parser.add_argument(
        "--max-papers",
        type=int,
        default=10_000,
        help="Target corpus_clean subset size including all 574 gold papers (default: 10000).",
    )
    parser.add_argument(
        "--max-queries",
        type=int,
        default=None,
        help="Optional query cap during evaluation (default: all 597 queries).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="SPECTER2 & PgVector ingestion batch size (default: 32).",
    )
    parser.add_argument(
        "--local-specter",
        action="store_true",
        help="Run SPECTER2 locally in-process instead of TCP Node C for this run.",
    )
    parser.add_argument(
        "--refresh-golden",
        action="store_true",
        help="Re-download and overwrite benchmark/LitSearch/golden_dataset.json.",
    )
    return parser


def main() -> int:
    """Execute LitSearch golden dataset creation, ingestion, and Recall@K evaluation."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    console.print(
        Panel(
            "[bold cyan]princeton-nlp/LitSearch Benchmark & Recall@K Evaluator[/bold cyan]\n"
            "[dim]Clean Architecture • Streaming Parquet • SPECTER2 • PostgreSQL pgvector[/dim]",
            border_style="cyan",
        )
    )

    from dataclasses import replace

    container = PipelineDependencyInjectionContainer()
    if args.local_specter:
        container.specter_config = replace(container.specter_config, adapter_mode="in_process")

    use_case = container.build_litsearch_benchmark_use_case(batch_size=args.batch_size)

    def _on_ingest(done: int, target: int, new_cnt: int, rate: float) -> None:
        console.print(
            f"[dim]LitSearch Ingest [{done}/{target}] new={new_cnt} speed={rate:.2f} papers/s[/dim]"
        )

    def _on_eval(done: int, total: int) -> None:
        console.print(f"[dim]Evaluating Recall@K [{done}/{total}] queries...[/dim]")

    report = use_case.execute(
        stage=args.stage,
        max_papers=args.max_papers,
        max_queries=args.max_queries,
        force_golden_refresh=args.refresh_golden,
        on_ingest_progress=_on_ingest,
        on_eval_progress=_on_eval,
    )

    retrieval = report.get("retrieval") or {}
    if retrieval.get("recall_at_k"):
        table = Table(title="LitSearch Retrieval Recall@K Summary", header_style="bold green")
        table.add_column("Metric", style="bold")
        table.add_column("Value", justify="right")
        for k, v in retrieval["recall_at_k"].items():
            table.add_row(k.upper(), f"{v * 100:.2f}%")
        table.add_row("MRR@10", f"{retrieval.get('mrr_at_10', 0.0):.4f}")
        tot_lat = (retrieval.get("latency_ms") or {}).get("total_ms") or {}
        if tot_lat:
            table.add_row("Latency p50 / p95 (ms)", f"{tot_lat.get('p50_ms', 0)} / {tot_lat.get('p95_ms', 0)}")
        console.print(table)

    console.print(f"[green]Golden dataset:[/green] {report.get('golden_dataset_path')}")
    console.print(f"[green]Evaluation report:[/green] {use_case.evaluation_report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
