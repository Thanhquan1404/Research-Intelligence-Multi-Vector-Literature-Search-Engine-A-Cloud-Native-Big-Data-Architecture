#!/usr/bin/env python3
"""Launch the Rich live terminal UI dashboard monitoring pipeline telemetry events."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from configs.pipeline_dependency_injection_container import (  # noqa: E402
    PipelineDependencyInjectionContainer,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_dashboard.py",
        description=(
            "Launch the Rich live terminal UI dashboard monitoring pipeline events.\n"
            "Runs with zero required parameters using settings in configs/rich_terminal_dashboard_config.py."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python scripts/run_dashboard.py
  python scripts/run_dashboard.py --help
""",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    container = PipelineDependencyInjectionContainer()
    use_case = container.build_dashboard_use_case()
    return use_case.execute()


if __name__ == "__main__":
    raise SystemExit(main())
