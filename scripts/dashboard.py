#!/usr/bin/env python3
"""Real-time Rich terminal UI dashboard monitoring arXiv pipeline JSONL events."""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401

from rich.layout import Layout  # noqa: E402
from rich.live import Live  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402
from rich.text import Text  # noqa: E402

from shared.config import get_settings  # noqa: E402

_ICONS = {
    "pending": "[dim]·[/dim]",
    "running": "[cyan]●[/cyan]",
    "accepted": "[green]✓[/green]",
    "flagged": "[yellow]⚠[/yellow]",
    "quarantined": "[red]✗[/red]",
}


class PaperState:
    """Live per-paper status tracked from pipeline events."""

    __slots__ = (
        "doc_id",
        "title",
        "status",
        "chars",
        "sections",
        "reasons",
        "duration",
        "stage",
    )

    def __init__(self, doc_id: str, title: str = "") -> None:
        self.doc_id = doc_id
        self.title = title
        self.status = "pending"
        self.chars = 0
        self.sections = 0
        self.reasons: list[str] = []
        self.duration = 0.0
        self.stage = "queued"


class RunState:
    """Aggregated state of the active pipeline run."""

    def __init__(self) -> None:
        self.run_id = ""
        self.total = 0
        self.papers: OrderedDict[str, PaperState] = OrderedDict()
        self.started_at = 0.0
        self.completed_at = 0.0
        self.counts = {"accepted": 0, "flagged": 0, "quarantined": 0}

    def handle(self, evt: dict) -> None:
        """Apply one parsed JSONL event onto current dashboard state."""
        t = evt.get("type", "")
        rid = evt.get("run_id", "")
        doc_id = evt.get("doc_id", "")

        if t == "run.started":
            if rid != self.run_id:
                self.__init__()
                self.run_id = rid
                self.total = evt.get("total", 0)
                self.started_at = time.time()
            return

        p = self.papers.get(doc_id)

        if t == "paper.discovered" and doc_id:
            if doc_id not in self.papers:
                self.papers[doc_id] = PaperState(doc_id, evt.get("title", ""))
            return

        if t == "paper.fetch.completed" and p:
            p.chars = evt.get("chars", 0)
            p.status = "running"
            p.stage = "extract sections"
            return

        if t == "paper.sections.extracted" and p:
            p.sections = evt.get("count", 0)
            p.stage = "classify roles"
            return

        if t == "paper.gate.evaluated" and p:
            p.status = evt.get("status", "flagged")
            p.reasons = evt.get("reasons", [])
            p.stage = "gate"
            return

        if t == "paper.completed" and p:
            p.duration = evt.get("duration_s", 0.0)
            p.status = evt.get("status", p.status)
            if evt.get("reasons"):
                p.reasons = evt["reasons"]
            p.stage = "done"
            return

        if t == "run.completed":
            self.completed_at = time.time()
            self.counts = evt.get("counts", self.counts)


def render_header(state: RunState) -> Panel:
    elapsed = (state.completed_at or time.time()) - (state.started_at or time.time())
    done = sum(
        1
        for p in state.papers.values()
        if p.status in ("accepted", "flagged", "quarantined")
    )
    total = state.total or len(state.papers)
    status = "COMPLETED" if state.completed_at else "RUNNING"
    line = Text()
    line.append("arXiv Pipeline Monitor", style="bold white")
    line.append(f"  ·  Run {state.run_id or '—'}", style="dim")
    line.append(f"  ·  {done}/{total}", style="bold cyan")
    line.append(
        f"  ·  {status}",
        style="bold green" if state.completed_at else "bold yellow",
    )
    line.append(f"  ·  {elapsed:.1f}s", style="dim")
    return Panel(line, style="cyan", height=3)


def render_strip(state: RunState) -> Panel:
    if not state.papers:
        return Panel(
            Text.from_markup("[dim]waiting for events…[/dim]"),
            style="dim",
            height=3,
            title="Progress",
        )
    chars = [_ICONS.get(p.status, "[dim]?[/dim]") for p in state.papers.values()]
    return Panel(
        Text.from_markup(" ".join(chars)),
        style="dim",
        height=3,
        title="Progress",
        title_align="left",
    )


def render_table(state: RunState) -> Table:
    table = Table(
        expand=True,
        show_header=True,
        header_style="bold",
        border_style="dim",
        padding=(0, 1),
    )
    table.add_column("ID", style="dim", width=16, no_wrap=True)
    table.add_column("Status", width=16, no_wrap=True)
    table.add_column("Time", justify="right", width=6)
    table.add_column("Sec", justify="right", width=4)
    table.add_column("Chars", justify="right", width=7)
    table.add_column("Reason / stage", overflow="ellipsis", no_wrap=True)
    for p in state.papers.values():
        status_text = f"{_ICONS.get(p.status, '?')} {p.status.upper()}"
        reason = p.reasons[0] if p.reasons else p.stage
        table.add_row(
            p.doc_id.replace("arxiv_", ""),
            status_text,
            f"{p.duration:.1f}s" if p.duration else "—",
            str(p.sections) if p.sections else "—",
            f"{p.chars // 1000}K" if p.chars else "—",
            reason,
        )
    return table


def render_footer(state: RunState) -> Panel:
    counts = {"accepted": 0, "flagged": 0, "quarantined": 0}
    for p in state.papers.values():
        if p.status in counts:
            counts[p.status] += 1
    elapsed = (state.completed_at or time.time()) - (state.started_at or time.time())
    done = sum(counts.values())
    rate = done / elapsed if elapsed > 0 and done else 0.0
    total = state.total or len(state.papers)
    remaining = max(total - done, 0)
    eta = remaining / rate if rate > 0 else 0
    line = Text.from_markup(
        f"[green]✓ {counts['accepted']}[/green]   "
        f"[yellow]⚠ {counts['flagged']}[/yellow]   "
        f"[red]✗ {counts['quarantined']}[/red]      "
        f"rate [bold]{rate:.2f}[/bold] p/s   "
        f"ETA [bold]{eta:.0f}s[/bold]"
    )
    return Panel(line, style="dim", height=3)


def build_layout(state: RunState) -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(render_header(state), size=3, name="header"),
        Layout(render_strip(state), size=3, name="strip"),
        Layout(render_table(state), name="table"),
        Layout(render_footer(state), size=3, name="footer"),
    )
    return layout


def tail_forever(
    directory: Path,
    state: RunState,
    stop: threading.Event,
    *,
    from_start: bool = False,
) -> None:
    """Tail rotating ``events_*.jsonl`` files and feed events into ``state``."""
    fh = None
    inode = None
    first_attach = True
    while not stop.is_set():
        try:
            if not directory.exists():
                time.sleep(1)
                continue
            files = sorted(directory.glob("events_*.jsonl"))
            if not files:
                time.sleep(1)
                continue
            path = files[-1]
            st = path.stat()
            if fh is None or st.st_ino != inode:
                if fh:
                    fh.close()
                fh = path.open("r", encoding="utf-8")
                inode = st.st_ino
                if not (first_attach and from_start):
                    fh.seek(0, 2)
                first_attach = False
            line = fh.readline()
            if line:
                try:
                    state.handle(json.loads(line))
                except Exception:
                    pass
            else:
                time.sleep(0.15)
        except Exception:
            time.sleep(1)


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="dashboard.py",
        description="Launch the Rich live terminal UI tailing data/events/events_*.jsonl.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  --events-dir   {settings.events_dir}
  --refresh-hz   4.0

Examples:
  python scripts/dashboard.py
  python scripts/dashboard.py --from-start
  python scripts/dashboard.py --events-dir data/events --refresh-hz 8
""",
    )
    parser.add_argument(
        "--events-dir",
        type=Path,
        default=settings.events_dir,
        help=f"Directory containing events_*.jsonl files (default: {settings.events_dir}).",
    )
    parser.add_argument(
        "--from-start",
        action="store_true",
        help="Replay existing events in the latest log file before tailing new ones.",
    )
    parser.add_argument(
        "--refresh-hz",
        type=float,
        default=4.0,
        help="Rich terminal refresh rate in Hz (default: 4.0).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state = RunState()
    stop = threading.Event()
    threading.Thread(
        target=tail_forever,
        args=(args.events_dir, state, stop),
        kwargs={"from_start": args.from_start},
        daemon=True,
    ).start()
    try:
        with Live(
            build_layout(state),
            refresh_per_second=args.refresh_hz,
            screen=True,
        ) as live:
            while True:
                time.sleep(max(0.05, 1.0 / max(args.refresh_hz, 0.5)))
                live.update(build_layout(state))
    except KeyboardInterrupt:
        stop.set()
        print("Dashboard stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
