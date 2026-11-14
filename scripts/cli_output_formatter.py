"""Shared CLI formatting functions for pipeline runs and summaries."""

from __future__ import annotations

from typing import Any


def format_paper_line(index: int, total: int, result: dict[str, Any]) -> str:
    """Render a one-line status summary for a processed arXiv paper."""
    marks = {
        "accepted": "✓ ACCEPTED",
        "flagged": "⚠ FLAGGED",
        "quarantined": "✗ QUARANTINED",
    }
    mark = marks.get(result.get("status", ""), str(result.get("status", "")).upper())
    reasons = result.get("reasons") or []
    reason_str = f" ({', '.join(reasons)})" if reasons else ""
    return (
        f"  [{index}/{total}] {result.get('arxiv_id', ''):20} {mark}"
        f"  {result.get('n_sections', 0):>2} sections, "
        f"{result.get('total_chars', 0):>7} chars{reason_str}"
    )


def print_batch_summary(summary: dict[str, Any], skipped: list[str] | None = None) -> int:
    """Print batch status counts and return exit code (0 when 0 quarantined)."""
    counts = summary.get("counts", {})
    if skipped:
        print(f"    ({len(skipped)} skipped — raw PDF not found)")
    print(
        f"\nSummary: {counts.get('accepted', 0)} accepted · "
        f"{counts.get('flagged', 0)} flagged · "
        f"{counts.get('quarantined', 0)} quarantined"
    )
    return 0 if counts.get("quarantined", 0) == 0 else 1
