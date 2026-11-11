#!/usr/bin/env python3
"""Check upstream arXiv Atom XML API reachability and response latency."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401

from application.check_health import CheckHealthUseCase  # noqa: E402
from infrastructure.arxiv_api_client import ArxivApiClient  # noqa: E402
from infrastructure.filesystem_repo import FilesystemDocumentRepository  # noqa: E402
from shared.config import get_settings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="check_health.py",
        description="Verify arXiv Atom API connectivity and save data/health/health_check.json.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  endpoint   {settings.arxiv_api_url}
  timeout    {settings.timeout}s
  output     {settings.health_dir / 'health_check.json'}

Examples:
  python scripts/check_health.py
  python scripts/check_health.py --no-save --json
""",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Run the connectivity probe without writing data/health/health_check.json.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print compact single-line JSON instead of pretty-printed output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    use_case = CheckHealthUseCase(
        api=ArxivApiClient(settings),
        repo=FilesystemDocumentRepository(settings),
    )
    result = use_case.execute(save=not args.no_save)
    print(json.dumps([result], indent=None if args.json else 2))
    return 0 if result.get("status") == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
