#!/usr/bin/env python3
"""Run Quality Audit v5 over processed v0.3.2-arxiv paper outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401

from application.audit_papers import AuditPapersUseCase  # noqa: E402
from domain.quality_gate import norm_audit_heading  # noqa: E402
from infrastructure.filesystem_repo import FilesystemDocumentRepository  # noqa: E402
from shared.config import get_settings  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="audit_quality.py",
        description=(
            "Audit processed v0.3.2-arxiv papers for duplicate abstracts, mojibake,\n"
            "garbage headings, truncated headings, and high 'other' ratios (v5)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  input dir         {settings.arxiv_process_dir}
  schema prefix     {settings.current_schema_prefix}
  exit target       fresh-paper error rate < 10.0%

Examples:
  python scripts/audit_quality.py
  python scripts/audit_quality.py --sample
  python scripts/audit_quality.py --paper 2611.13912v1
  python scripts/audit_quality.py --include-stale --json
""",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Show up to 10 high-volume (>5K chars) 'other' headings to spot dictionary gaps.",
    )
    parser.add_argument(
        "--paper",
        metavar="ARXIV_ID",
        help="Audit and display top-level body headings for one specific arXiv ID.",
    )
    parser.add_argument(
        "--include-stale",
        action="store_true",
        help="Include papers with older schema_version instead of skipping them.",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Only display aggregate counts and pass/fail rate (skip per-paper details).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full audit result as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    repo = FilesystemDocumentRepository(settings)
    use_case = AuditPapersUseCase(repo=repo, settings=settings)

    if args.paper:
        detail = use_case.audit_single_paper(args.paper)
        if detail is None:
            print(f"✗ v0.3.json not found for {args.paper}")
            return 1
        if args.json:
            print(json.dumps(detail, indent=2, ensure_ascii=False))
            return 0
        print(f"── {detail['arxiv_id']} ──")
        print(f"schema_version: {detail['schema_version']}")
        print(f"fm abstract: {detail['abstract_chars']}c")
        print("\nbody headings:")
        for row in detail["body_rows"]:
            mark = "🗑" if row["is_garbage"] else " "
            print(
                f"  {mark} {row['key']!r:50} role={row['role']:15} {row['chars']:>6}c"
            )
        return 0

    report = use_case.execute(include_stale=args.include_stale)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["passed"] else 1

    total_fresh = report["total_fresh"]
    stale_docs = report["stale_docs"]
    print("\n=== Quality Audit v5 ===")
    print(f"  Fresh papers (schema {report['schema_prefix']}): {total_fresh}")
    print(f"  Stale papers (older schema):    {len(stale_docs)}")

    if stale_docs and not args.include_stale:
        print(f"\n  ⚠ {len(stale_docs)} stale paper(s) — audit measures OLD pipeline")
        print("  ➜ run: python scripts/process_arxiv.py --reprocess")
        for aid, schema in stale_docs[:5]:
            print(f"     {aid:22}  (schema: {schema})")
        if len(stale_docs) > 5:
            print(f"     ... and {len(stale_docs) - 5} more")

    if total_fresh == 0:
        print("\n  No fresh papers to audit.")
        return 0

    issues = report["issues"]
    print("\n=== Fresh paper issues ===")
    if not issues:
        print("  ✅ Clean — 0 issues in fresh papers.")
    else:
        for issue, count in issues.items():
            pct = 100 * count / total_fresh
            marker = "🔴" if pct > 20 else "🟡" if pct > 10 else "🟢"
            print(f"  {marker} {issue:35} {count:3}/{total_fresh} ({pct:.1f}%)")

    if not args.summary_only:
        paper_issues = report["paper_issues"]
        if paper_issues:
            print(f"\n=== Fresh papers with issues ({len(paper_issues)}) ===")
            for aid, iss in sorted(paper_issues.items()):
                print(f"  {aid:22} {', '.join(iss)}")

        garbage_examples = report["garbage_examples"]
        if garbage_examples:
            print(f"\n=== Garbage headings in fresh papers ({len(garbage_examples)}) ===")
            for aid, heading, chars in garbage_examples:
                print(f"  {aid:22} {chars:>6}c  {heading!r}")

        if args.sample and report["real_other_examples"]:
            print("\n=== 'Other' with real content (>5K chars — dictionary gap) ===")
            seen: set[str] = set()
            for aid, heading, chars in sorted(
                report["real_other_examples"], key=lambda x: -x[2]
            ):
                key = norm_audit_heading(heading)
                if key in seen:
                    continue
                seen.add(key)
                if len(seen) <= 10:
                    print(f"  {aid:22} {chars:>6}c  {heading!r}")

    error_pct = report["error_pct"]
    verdict = "✓ under 10% target" if report["passed"] else "⚠ above 10%"
    print(f"\nFresh-paper error rate: {error_pct:.1f}% ({verdict})")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
