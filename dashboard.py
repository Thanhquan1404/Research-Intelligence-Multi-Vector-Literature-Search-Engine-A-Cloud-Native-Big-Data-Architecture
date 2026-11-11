#!/usr/bin/env python3
"""Real-time TUI dashboard for the arXiv pipeline.

Reads data/events/events_*.jsonl. Auto-attaches to the most recent run
and auto-switches when a new run starts.
"""
from __future__ import annotations

import json
import threading
import time
from collections import OrderedDict
from pathlib import Path

from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

EVENTS_DIR = Path("data/events")


class PaperState:
    __slots__ = ("doc_id", "title", "status", "chars", "sections",
                 "reasons", "duration", "stage")

    def __init__(self, doc_id: str, title: str = ""):
        self.doc_id = doc_id
        self.title = title
        self.status = "pending"
        self.chars = 0
        self.sections = 0
        self.reasons: list[str] = []
        self.duration = 0.0
        self.stage = "queued"


class RunState:
    def __init__(self):
        self.run_id = ""
        self.total = 0
        self.papers: "OrderedDict[str, PaperState]" = OrderedDict()
        self.started_at = 0.0
        self.completed_at = 0.0
        self.counts = {"accepted": 0, "flagged": 0, "quarantined": 0}

    def handle(self, evt: dict) -> None:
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


# ── rendering ───────────────────────────────────────────────────────────
_ICONS = {"pending": "[dim]·[/dim]", "running": "[cyan]●[/cyan]",
          "accepted": "[green]✓[/green]", "flagged": "[yellow]⚠[/yellow]",
          "quarantined": "[red]✗[/red]"}


def render_header(state: RunState) -> Panel:
    elapsed = (state.completed_at or time.time()) - (state.started_at or time.time())
    done = sum(1 for p in state.papers.values()
               if p.status in ("accepted", "flagged", "quarantined"))
    total = state.total or len(state.papers)
    status = "COMPLETED" if state.completed_at else "RUNNING"
    line = Text()
    line.append("arXiv Pipeline Monitor", style="bold white")
    line.append(f"  ·  Run {state.run_id or '—'}", style="dim")
    line.append(f"  ·  {done}/{total}", style="bold cyan")
    line.append(f"  ·  {status}",
                style="bold green" if state.completed_at else "bold yellow")
    line.append(f"  ·  {elapsed:.1f}s", style="dim")
    return Panel(line, style="cyan", height=3)


def render_strip(state: RunState) -> Panel:
    if not state.papers:
        return Panel(Text.from_markup("[dim]waiting for events…[/dim]"),
                     style="dim", height=3, title="Progress")
    chars = [_ICONS.get(p.status, "[dim]?[/dim]") for p in state.papers.values()]
    return Panel(Text.from_markup(" ".join(chars)),
                 style="dim", height=3, title="Progress", title_align="left")


def render_table(state: RunState) -> Table:
    t = Table(expand=True, show_header=True, header_style="bold",
              border_style="dim", padding=(0, 1))
    t.add_column("ID", style="dim", width=16, no_wrap=True)
    t.add_column("Status", width=16, no_wrap=True)
    t.add_column("Time", justify="right", width=6)
    t.add_column("Sec", justify="right", width=4)
    t.add_column("Chars", justify="right", width=7)
    t.add_column("Reason / stage", overflow="ellipsis", no_wrap=True)
    for p in state.papers.values():
        status_text = f"{_ICONS.get(p.status,'?')} {p.status.upper()}"
        reason = p.reasons[0] if p.reasons else p.stage
        t.add_row(
            p.doc_id.replace("arxiv_", ""),
            status_text,
            f"{p.duration:.1f}s" if p.duration else "—",
            str(p.sections) if p.sections else "—",
            f"{p.chars // 1000}K" if p.chars else "—",
            reason,
        )
    return t


def render_footer(state: RunState) -> Panel:
    c = {"accepted": 0, "flagged": 0, "quarantined": 0}
    for p in state.papers.values():
        if p.status in c: c[p.status] += 1
    elapsed = (state.completed_at or time.time()) - (state.started_at or time.time())
    done = sum(c.values())
    rate = done / elapsed if elapsed > 0 and done else 0.0
    total = state.total or len(state.papers)
    remaining = max(total - done, 0)
    eta = remaining / rate if rate > 0 else 0
    line = Text.from_markup(
        f"[green]✓ {c['accepted']}[/green]   "
        f"[yellow]⚠ {c['flagged']}[/yellow]   "
        f"[red]✗ {c['quarantined']}[/red]      "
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


# ── tailer ──────────────────────────────────────────────────────────────
def tail_forever(directory: Path, state: RunState, stop: threading.Event) -> None:
    f = None
    inode = None
    while not stop.is_set():
        try:
            if not directory.exists():
                time.sleep(1); continue
            files = sorted(directory.glob("events_*.jsonl"))
            if not files:
                time.sleep(1); continue
            path = files[-1]
            st = path.stat()
            if f is None or st.st_ino != inode:
                if f: f.close()
                f = path.open("r", encoding="utf-8")
                inode = st.st_ino
                f.seek(0, 2)   # start at end
            line = f.readline()
            if line:
                try:
                    state.handle(json.loads(line))
                except Exception:
                    pass
            else:
                time.sleep(0.15)
        except Exception:
            time.sleep(1)


def main() -> None:
    state = RunState()
    stop = threading.Event()
    threading.Thread(target=tail_forever,
                     args=(EVENTS_DIR, state, stop), daemon=True).start()
    try:
        with Live(build_layout(state), refresh_per_second=4, screen=True) as live:
            while True:
                time.sleep(0.25)
                live.update(build_layout(state))
    except KeyboardInterrupt:
        stop.set()
        print("Dashboard stopped.")


if __name__ == "__main__":
    main()