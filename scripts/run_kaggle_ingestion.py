#!/usr/bin/env python3
"""Zero-parameter CLI runner for bounded 5-10 MB Kaggle CSV direct-ID ingestion."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Auto-re-exec into .venv if available and not already running inside it
_project_root = Path(__file__).resolve().parent.parent
_venv_python = _project_root / ".venv" / "bin" / "python"
if _venv_python.exists() and sys.prefix != str(_project_root / ".venv"):
    os.execv(str(_venv_python), [str(_venv_python), *sys.argv])

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402

from configs.kaggle_csv_ingestion_config import KaggleCsvIngestionConfig  # noqa: E402
from configs.pipeline_dependency_injection_container import (  # noqa: E402
    PipelineDependencyInjectionContainer,
)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser with zero-parameter defaults and examples."""
    parser = argparse.ArgumentParser(
        prog="run_kaggle_ingestion.py",
        description=(
            "Streams kaggle/arXiv_scientific_dataset.csv in bounded 5-10 MB RAM chunks, "
            "normalizes arXiv IDs, fetches PDFs directly by ID into data/raw_responses, "
            "and runs 50-paper Burn-Mode structuring (MinIO Parquet) + batched SPECTER2 -> PgVector.\n\n"
            "Configured via configs/kaggle_csv_ingestion_config.py and .env."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/run_kaggle_ingestion.py --limit 5 --reset-checkpoint   # 5-ID live check\n"
            "  python scripts/run_kaggle_ingestion.py                                # Full 10,000-paper run\n"
            "  python scripts/run_kaggle_ingestion.py --help                         # Show CLI options\n"
        ),
    )
    parser.add_argument("--limit", type=int, default=None, help="Override target papers to ingest (default: 10000).")
    parser.add_argument("--batch-size", type=int, default=None, help="Override batch size (default: 50).")
    parser.add_argument("--chunk-mb", type=int, default=None, help="Override CSV RAM chunk size in MB (5-10, default: 8).")
    parser.add_argument("--reset-checkpoint", action="store_true", default=False, help="Restart CSV streaming from row 0.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute chunked Kaggle CSV direct-ID ingestion."""
    args = build_parser().parse_args(argv)
    console = Console()
    cfg = KaggleCsvIngestionConfig.from_env()

    limit = args.limit if args.limit is not None else cfg.target_papers
    batch_size = args.batch_size if args.batch_size is not None else cfg.batch_size
    chunk_mb = args.chunk_mb if args.chunk_mb is not None else cfg.chunk_size_mb

    console.print(
        Panel(
            f"[bold cyan]Kaggle CSV Direct-ID Burn-Mode Ingestion[/bold cyan]\n"
            f"[bold]CSV Path:[/bold] {cfg.csv_path}\n"
            f"[bold]RAM Chunk Size:[/bold] {chunk_mb} MB (bounded 5-10 MB)\n"
            f"[bold]Batch Size:[/bold] {batch_size} papers\n"
            f"[bold]Target Papers:[/bold] {limit}",
            border_style="cyan",
            title="Kaggle CSV Pipeline",
        )
    )

    container = PipelineDependencyInjectionContainer()
    uc = container.build_kaggle_csv_ingestion_use_case()
    summary = uc.execute(
        limit=limit,
        batch_size=batch_size,
        chunk_size_mb=chunk_mb,
        categories=cfg.categories or None,
        reset_checkpoint=args.reset_checkpoint,
    )

    console.print(
        f"[bold green]✔ Kaggle CSV Ingestion Finished in {summary.duration_seconds}s[/bold green] — "
        f"batches={summary.batches_executed}, attempted={summary.papers_attempted}, "
        f"downloaded={summary.papers_downloaded}, structured={summary.papers_structured}, "
        f"vectorized={summary.papers_vectorized}, checkpoint_byte={summary.last_byte_offset}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
