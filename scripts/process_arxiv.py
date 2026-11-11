#!/usr/bin/env python3
"""Structure downloaded arXiv PDFs into v0.3.2 JSON, classify IMRaD roles, and gate quality."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401
from _helpers import format_paper_line, print_batch_summary  # noqa: E402

from application.process_papers import ProcessPapersUseCase  # noqa: E402
from infrastructure.arxiv_api_client import ArxivApiClient  # noqa: E402
from infrastructure.event_emitter import JsonlEventEmitter  # noqa: E402
from infrastructure.filesystem_repo import FilesystemDocumentRepository  # noqa: E402
from infrastructure.pypdf_extractor import PypdfExtractor  # noqa: E402
from shared.config import get_settings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="process_arxiv.py",
        description=(
            "Parse cached arXiv PDFs into hierarchical v0.3.2-arxiv JSON trees,\n"
            "map IMRaD section roles, evaluate quality gates, and write _summary.{json,csv}."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  input manifest   {settings.raw_dir / 'access_log.json'}
  output dir       {settings.arxiv_process_dir}
  events dir       {settings.events_dir}

Examples:
  python scripts/process_arxiv.py
  python scripts/process_arxiv.py --reprocess
  python scripts/process_arxiv.py --inspect 2611.13912v1
  python scripts/process_arxiv.py --dump-unknowns
""",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--reprocess",
        "--reprocess-all",
        dest="reprocess",
        action="store_true",
        help="Re-parse every existing folder in data/arxiv_processing/ using cached raw PDFs.",
    )
    mode.add_argument(
        "--inspect",
        metavar="ARXIV_ID",
        help="Pretty-print the body section tree, IMRaD roles, and quality gate for one paper.",
    )
    mode.add_argument(
        "--dump-unknowns",
        action="store_true",
        help="List distinct headings classified as 'other' with >= 500 characters across corpus.",
    )
    parser.add_argument(
        "--fetch-missing-meta",
        action="store_true",
        help="With --reprocess, query the arXiv Atom API for papers missing cached authors.",
    )
    parser.add_argument(
        "--save-text",
        action="store_true",
        help="Also write repaired full text .txt files into data/extracted/.",
    )
    parser.add_argument(
        "--no-events",
        action="store_true",
        help="Disable emitting real-time JSONL telemetry events to data/events/.",
    )
    return parser


def _print_inspect_view(arxiv_id: str, doc: dict) -> None:
    def walk(node: dict, depth: int = 0) -> None:
        sr = node.get("section_role") or {}
        pad = "  " * depth
        n = len(node.get("knowledge", ""))
        print(
            f"{pad}{node.get('heading', '')!r:60}  "
            f"role={sr.get('canonical_role', '-'):15} "
            f"group={sr.get('role_group', '-'):12} {n:>6}c"
        )
        for sub in node.get("subsections", {}).values():
            walk(sub, depth + 1)

    print(f"── {arxiv_id}: body tree ──")
    for node in doc.get("body", {}).values():
        walk(node)
    print("\n── quality_gate ──")
    print(json.dumps(doc.get("quality_gate", {}), indent=2))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    settings.ensure_dirs()

    repo = FilesystemDocumentRepository(settings)
    emitter = None if (args.no_events or args.inspect or args.dump_unknowns) else JsonlEventEmitter(settings.events_dir)
    use_case = ProcessPapersUseCase(
        repo=repo,
        extractor=PypdfExtractor(),
        api=ArxivApiClient(settings),
        emitter=emitter,
        settings=settings,
    )

    if args.inspect:
        doc = use_case.inspect_paper(args.inspect)
        if doc is None:
            print(f"✗ v0.3.json not found for {args.inspect}")
            return 1
        _print_inspect_view(args.inspect, doc)
        return 0

    if args.dump_unknowns:
        unknowns = use_case.dump_unknowns()
        if not unknowns:
            print("No unknown-role sections with >=500 chars.")
            return 0
        for heading, count in unknowns:
            print(f"{count:>3}  {heading}")
        print(f"\nTotal distinct unknown headings: {len(unknowns)}")
        return 0

    def on_progress(idx: int, total: int, res: dict) -> None:
        print(format_paper_line(idx, total, res))

    if args.reprocess:
        summary, skipped = use_case.reprocess_all(
            fetch_missing_meta=args.fetch_missing_meta,
            save_text=args.save_text,
            on_progress=on_progress,
        )
        total = summary.get("total", 0)
        if total == 0:
            print(f"No papers to reprocess (skipped {len(skipped)}).")
            return 0
        print(f"=== Reprocessed {total} arXiv paper(s) from cached PDFs ===")
        return print_batch_summary(summary, skipped=skipped)

    summary = use_case.process_from_access_log(
        save_text=args.save_text,
        on_progress=on_progress,
    )
    if summary.get("total", 0) == 0:
        print("No arXiv entries in access log.")
        return 0
    return print_batch_summary(summary)


if __name__ == "__main__":
    raise SystemExit(main())
