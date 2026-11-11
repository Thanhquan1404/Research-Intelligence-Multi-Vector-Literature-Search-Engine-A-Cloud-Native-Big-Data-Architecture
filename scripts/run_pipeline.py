#!/usr/bin/env python3
"""Run the end-to-end arXiv raw-data acquisition and structuring pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401
from _helpers import format_paper_line, print_batch_summary  # noqa: E402

from application.audit_papers import AuditPapersUseCase  # noqa: E402
from application.check_health import CheckHealthUseCase  # noqa: E402
from application.ingest_papers import IngestPapersUseCase  # noqa: E402
from application.process_papers import ProcessPapersUseCase  # noqa: E402
from domain.models import IngestRecord  # noqa: E402
from infrastructure.arxiv_api_client import ArxivApiClient  # noqa: E402
from infrastructure.arxiv_pdf_fetcher import ArxivPdfFetcher  # noqa: E402
from infrastructure.event_emitter import JsonlEventEmitter  # noqa: E402
from infrastructure.filesystem_repo import FilesystemDocumentRepository  # noqa: E402
from infrastructure.pypdf_extractor import PypdfExtractor  # noqa: E402
from shared.config import get_settings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    cats_default = " ".join(settings.arxiv_categories)
    parser = argparse.ArgumentParser(
        prog="run_pipeline.py",
        description=(
            "Execute the 3-stage arXiv raw-data pipeline:\n"
            "  1. Connectivity health check\n"
            "  2. Atom discovery + polite PDF download\n"
            "  3. PDF section structuring, IMRaD role mapping & quality gate\n"
            "(Optionally followed by Audit v5)"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  --limit        {settings.per_source_limit}
  --categories   {cats_default}

Examples:
  python scripts/run_pipeline.py
  python scripts/run_pipeline.py --limit 10 --audit
  python scripts/run_pipeline.py --reprocess --audit
  python scripts/run_pipeline.py --skip-health --skip-ingest
""",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=settings.per_source_limit,
        help=f"Maximum number of papers to ingest (default: {settings.per_source_limit}).",
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        default=list(settings.arxiv_categories),
        help=f"arXiv categories to query (default: {cats_default}).",
    )
    parser.add_argument(
        "--skip-health",
        action="store_true",
        help="Skip Stage 1 connectivity check.",
    )
    parser.add_argument(
        "--skip-ingest",
        action="store_true",
        help="Skip Stage 2 discovery and download (process existing access_log.json).",
    )
    parser.add_argument(
        "--reprocess",
        action="store_true",
        help="Offline mode: skip health/ingest and re-parse cached PDFs in data/arxiv_processing/.",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Run Audit v5 quality check after processing completes.",
    )
    parser.add_argument(
        "--no-events",
        action="store_true",
        help="Disable JSONL telemetry event emission.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    settings.ensure_dirs()

    api = ArxivApiClient(settings)
    repo = FilesystemDocumentRepository(settings)
    extractor = PypdfExtractor()

    if not args.reprocess and not args.skip_health:
        print("=== Stage 1/3: arXiv Health Check ===")
        health = CheckHealthUseCase(api=api, repo=repo).execute(save=True)
        print(f"  status={health['status']} http={health.get('http', '-')} {health['detail']}")
        if health["status"] != "OK":
            return 1

    if not args.reprocess and not args.skip_ingest:
        print("\n=== Stage 2/3: Discover & Download arXiv PDFs ===")
        ingest = IngestPapersUseCase(
            api=api,
            downloader=ArxivPdfFetcher(settings),
            repo=repo,
        )

        def on_dl(idx: int, total: int, rec: IngestRecord) -> None:
            status = "OK" if not rec.error else f"FAIL ({rec.error})"
            print(f"  [{idx}/{total}] {rec.native_id:20} {status}")

        papers, records = ingest.execute(
            categories=args.categories,
            limit=args.limit,
            on_progress=on_dl,
        )
        ok = sum(1 for r in records if not r.error)
        print(f"  Discovered {len(papers)}, downloaded/cached {ok}/{len(records)}")
        if ok == 0:
            return 1

    print("\n=== Stage 3/3: Structure & Quality Gate ===")
    emitter = None if args.no_events else JsonlEventEmitter(settings.events_dir)
    process_uc = ProcessPapersUseCase(
        repo=repo,
        extractor=extractor,
        api=api,
        emitter=emitter,
        settings=settings,
    )

    def on_proc(idx: int, total: int, res: dict) -> None:
        print(format_paper_line(idx, total, res))

    if args.reprocess:
        summary, skipped = process_uc.reprocess_all(on_progress=on_proc)
        rc = print_batch_summary(summary, skipped=skipped)
    else:
        summary = process_uc.process_from_access_log(on_progress=on_proc)
        rc = print_batch_summary(summary)

    if args.audit:
        print("\n=== Post-Run Audit v5 ===")
        audit_report = AuditPapersUseCase(repo=repo, settings=settings).execute()
        print(
            f"  Fresh papers: {audit_report['total_fresh']} · "
            f"Stale: {len(audit_report['stale_docs'])} · "
            f"Error rate: {audit_report['error_pct']:.1f}%"
        )
        if not audit_report["passed"]:
            return 1

    return rc


if __name__ == "__main__":
    raise SystemExit(main())
