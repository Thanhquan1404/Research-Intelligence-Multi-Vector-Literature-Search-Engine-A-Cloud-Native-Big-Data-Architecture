#!/usr/bin/env python3
"""Execute the end-to-end arXiv raw-data acquisition, structuring, and quality pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401
from cli_output_formatter import format_paper_line, print_batch_summary  # noqa: E402

from configs.pipeline_dependency_injection_container import (  # noqa: E402
    PipelineDependencyInjectionContainer,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_pipeline.py",
        description=(
            "Execute the end-to-end arXiv acquisition, structuring, and quality audit pipeline.\n"
            "Runs with zero required parameters using settings in configs/arxiv_pipeline_orchestration_config.py."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python scripts/run_pipeline.py
  python scripts/run_pipeline.py --help
""",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    container = PipelineDependencyInjectionContainer()

    print("Starting arXiv acquisition & structuring pipeline...")

    def on_ingest_progress(idx: int, total: int, rec: Any) -> None:
        status_str = f"HTTP {rec.status}" if rec.status else (rec.error or "error")
        print(f"  [ingest {idx}/{total}] {rec.native_id:20} {status_str}")

    def on_struct_progress(idx: int, total: int, res: dict) -> None:
        print(format_paper_line(idx, total, res))

    use_case = container.build_pipeline_use_case(
        on_ingest_progress=on_ingest_progress,
        on_struct_progress=on_struct_progress,
    )
    outcome = use_case.execute()

    for st_res in outcome.get("station_results", []):
        print(f"  Station '{st_res.station_name}': {st_res.status}")

    if outcome.get("status") == "FAIL":
        print(f"\nPipeline failed: {outcome.get('error', 'Unknown error')}")
        return 1

    summary = outcome.get("summary", {})
    if summary:
        exit_code = print_batch_summary(summary)
    else:
        exit_code = 0

    audit = outcome.get("audit", {})
    if audit:
        status_label = "PASSED" if audit.get("passed") else "FAILED"
        print(f"Audit v5 Target: {status_label} (error rate: {audit.get('error_pct', 0.0)}%, target: <{audit.get('target_pct', 10.0)}%)")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
