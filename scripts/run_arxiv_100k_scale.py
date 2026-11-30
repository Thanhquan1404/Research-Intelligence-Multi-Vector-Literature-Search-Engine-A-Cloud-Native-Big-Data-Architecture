#!/usr/bin/env python3
"""Zero-parameter CLI runner for Priority Plan 2 (10,000 -> 100,000-paper scaling & eval)."""

from __future__ import annotations

import argparse
from dataclasses import replace
import sys
from typing import Any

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
    """Build argument parser with zero-parameter usage and examples."""
    parser = argparse.ArgumentParser(
        description=(
            "Priority Plan 2 runner scaling the corpus from 11,000 to 100,000 papers "
            "(64,183 LitSearch full-text + 35,817 arXiv papers) with fail-closed VM disk "
            "pre-flight checks, 65k/100k Recall@K re-evaluation, and manual golden template scaffolding."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Configuration:\n"
            "  Reads .env via PipelineDependencyInjectionContainer (MinIO, pgvector, SPECTER2, VM_HOST).\n\n"
            "Examples:\n"
            "  python scripts/run_arxiv_100k_scale.py --stage preflight\n"
            "  python scripts/run_arxiv_100k_scale.py --stage litsearch-full\n"
            "  python scripts/run_arxiv_100k_scale.py --stage arxiv-atom --target-total 100000\n"
            "  python scripts/run_arxiv_100k_scale.py --stage scaffold-golden\n"
            "  python scripts/run_arxiv_100k_scale.py --stage evaluate\n"
            "  python scripts/run_arxiv_100k_scale.py --help\n"
        ),
    )
    parser.add_argument(
        "--stage",
        choices=["preflight", "all", "litsearch-full", "arxiv-atom", "scaffold-golden", "evaluate"],
        default="preflight",
        help="Priority 2 scaling stage to execute (default: preflight).",
    )
    parser.add_argument(
        "--target-total",
        type=int,
        default=100_000,
        help="Target total indexed papers across PgVector & Parquet Lake (default: 100000).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="SPECTER2 & PgVector batch size (default: 32).",
    )
    parser.add_argument(
        "--max-queries",
        type=int,
        default=None,
        help="Optional cap on evaluation queries (default: all queries).",
    )
    parser.add_argument(
        "--local-specter",
        action="store_true",
        help="Run SPECTER2 locally in-process instead of TCP Node C.",
    )
    parser.add_argument(
        "--bypass-disk-gate",
        action="store_true",
        help="Override fail-closed >=10 GiB Ubuntu VM free disk check (not recommended).",
    )
    return parser


def _print_preflight(console: Console, pre: Any) -> None:
    vm = pre.vm_disk
    free_gb = (vm.free_bytes / (1024**3)) if vm.free_bytes is not None else None
    total_gb = (vm.total_bytes / (1024**3)) if vm.total_bytes is not None else None
    req_gb = pre.required_free_bytes / (1024**3)

    table = Table(title="Priority Plan 2 Pre-Flight Gate", border_style="cyan")
    table.add_column("Check", style="bold white")
    table.add_column("Measured State", style="cyan")
    table.add_column("Threshold / Gate", style="dim")

    table.add_row(
        "5-Stage Cluster Health",
        "READY" if pre.stages_ready else "DOWN",
        "All required stages UP",
    )
    table.add_row(
        f"Ubuntu VM '/' Disk ({vm.host})",
        f"{free_gb:.2f} GiB free / {total_gb:.2f} GiB" if free_gb is not None else (vm.error_message or "Unknown"),
        f">= {req_gb:.2f} GiB free",
    )
    table.add_row(
        "Ubuntu VM Swap",
        f"{vm.swap_total_mb} MB" if vm.swap_total_mb is not None else "Unknown",
        "Recommended >= 2048 MB",
    )
    table.add_row(
        "PgVector Indexed Rows",
        str(pre.existing_pgvector_rows),
        "100,000 target",
    )
    table.add_row(
        "MinIO Parquet Objects",
        str(pre.existing_parquet_objects),
        "100,000 target",
    )
    table.add_row(
        "MinIO Raw PDF Objects",
        str(pre.existing_raw_pdf_objects),
        "1,000 calibration PDFs kept",
    )
    console.print(table)
    for reason in pre.reasons:
        console.print(f"[yellow]! {reason}[/yellow]")
    badge = "[bold green]PRE-FLIGHT PASSED[/bold green]" if pre.passed else "[bold red]PRE-FLIGHT BLOCKED[/bold red]"
    console.print(badge)


def main(argv: list[str] | None = None) -> int:
    """Execute Priority Plan 2 workflow."""
    args = build_parser().parse_args(argv)
    console = Console()
    console.print(
        Panel(
            "[bold cyan]Priority Plan 2 — 100k Corpus Scaling & Benchmark[/bold cyan]\n"
            "[dim]Fast Hybrid (64,183 LitSearch + 35,817 arXiv) • Burn Parquet + pgvector[/dim]",
            border_style="cyan",
        )
    )

    container = PipelineDependencyInjectionContainer()
    if args.local_specter:
        container.specter_config = replace(container.specter_config, adapter_mode="in_process")

    use_case = container.build_arxiv_100k_scale_use_case(batch_size=args.batch_size)

    def _on_ingest(done: int, target: int, new_cnt: int, rate: float) -> None:
        console.print(f"[dim]Ingest [{done}/{target}] new={new_cnt} rate={rate:.2f} papers/s[/dim]")

    def _on_eval(done: int, total: int) -> None:
        console.print(f"[dim]Evaluating Recall@K [{done}/{total}] queries...[/dim]")

    try:
        result = use_case.execute(
            stage=args.stage,
            target_total=args.target_total,
            max_queries=args.max_queries,
            bypass_disk_gate=args.bypass_disk_gate,
            on_ingest_progress=_on_ingest,
            on_eval_progress=_on_eval,
        )
    except RuntimeError as exc:
        pre = use_case.run_preflight()
        _print_preflight(console, pre)
        console.print(f"[bold red]{exc}[/bold red]")
        return 2

    _print_preflight(console, result["preflight"])
    if args.stage == "preflight":
        return 0 if result["preflight"].passed else 2

    if "golden_template_path" in result:
        console.print(f"[green]Scaffolded manual golden template -> {result['golden_template_path']}[/green]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
