#!/usr/bin/env python3
"""Discover recent arXiv AI papers via Atom API and download raw PDFs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401

from application.ingest_papers import IngestPapersUseCase  # noqa: E402
from domain.models import IngestRecord  # noqa: E402
from infrastructure.arxiv_api_client import ArxivApiClient  # noqa: E402
from infrastructure.arxiv_pdf_fetcher import ArxivPdfFetcher  # noqa: E402
from infrastructure.filesystem_repo import FilesystemDocumentRepository  # noqa: E402
from infrastructure.pypdf_extractor import PypdfExtractor  # noqa: E402
from shared.config import get_settings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    cats_default = " ".join(settings.arxiv_categories)
    parser = argparse.ArgumentParser(
        prog="ingest_arxiv.py",
        description=(
            "Discover recent arXiv papers (with full Atom metadata) and download raw PDFs.\n"
            "Saves data/post_urls/ai_post_urls.json and data/raw_responses/access_log.json."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  --limit        {settings.per_source_limit}
  --categories   {cats_default}
  politeness     {settings.arxiv_sleep_seconds}s between requests

Examples:
  python scripts/ingest_arxiv.py
  python scripts/ingest_arxiv.py --limit 10 --categories cs.AI cs.CL
  python scripts/ingest_arxiv.py --discover-only
  python scripts/ingest_arxiv.py --download-only --save-text
""",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=settings.per_source_limit,
        help=f"Maximum number of papers to discover/download (default: {settings.per_source_limit}).",
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        default=list(settings.arxiv_categories),
        help=f"arXiv category codes to query in order (default: {cats_default}).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--discover-only",
        action="store_true",
        help="Only query Atom metadata and update ai_post_urls.json; skip PDF downloads.",
    )
    mode.add_argument(
        "--download-only",
        action="store_true",
        help="Skip Atom discovery and download PDFs for existing ai_post_urls.json entries.",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download PDFs even if valid cached copies already exist in data/raw_responses/.",
    )
    parser.add_argument(
        "--save-text",
        action="store_true",
        help="Also extract plain UTF-8 .txt files into data/extracted/ during ingestion.",
    )
    return parser


def _print_download_progress(index: int, total: int, rec: IngestRecord) -> None:
    if rec.error:
        print(f"  [{index}/{total}] {rec.native_id:20} ✗ FAILED ({rec.error})")
    else:
        kb = round(rec.bytes_size / 1024, 1)
        print(f"  [{index}/{total}] {rec.native_id:20} ✓ OK ({kb} KB)")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    settings.ensure_dirs()

    use_case = IngestPapersUseCase(
        api=ArxivApiClient(settings),
        downloader=ArxivPdfFetcher(settings),
        repo=FilesystemDocumentRepository(settings),
        extractor=PypdfExtractor() if args.save_text else None,
    )

    papers, records = use_case.execute(
        categories=args.categories,
        limit=args.limit,
        discover_only=args.discover_only,
        download_only=args.download_only,
        force_download=args.force_download,
        save_text=args.save_text,
        on_progress=_print_download_progress,
    )

    print(f"\nDiscovered: {len(papers)} arXiv paper(s)")
    if args.discover_only:
        return 0 if papers else 1

    ok_count = sum(1 for r in records if not r.error)
    fail_count = len(records) - ok_count
    print(f"Downloaded/cached: {ok_count} ok, {fail_count} failed")
    return 0 if ok_count > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
