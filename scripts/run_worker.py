#!/usr/bin/env python3
"""Zero-parameter standalone CLI runner for the Managed Data Ingestion Worker.

Runs independently from FastAPI (scripts/run_api.py), seeding initial settings
from .env into data/worker/worker_settings.json, enforcing the fail-closed
5-stage pre-flight readiness gate before every cycle, and coordinating with
FastAPI via atomic JSON IPC files in data/worker/.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Auto-re-exec into .venv if available and not already running inside it
_project_root = Path(__file__).resolve().parent.parent
_venv_python = _project_root / ".venv" / "bin" / "python"
if _venv_python.exists() and sys.prefix != str(_project_root / ".venv"):
    os.execv(str(_venv_python), [str(_venv_python), *sys.argv])

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402

from configs.pipeline_dependency_injection_container import (  # noqa: E402
    PipelineDependencyInjectionContainer,
)
from src.domain.entities.ingestion_worker_state import (  # noqa: E402
    IngestionWorkerRuntimeState,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser with zero-parameter usage and examples."""
    parser = argparse.ArgumentParser(
        prog="run_worker.py",
        description=(
            "Standalone Managed Data Ingestion Worker for the arXiv Lakehouse pipeline.\n"
            "Initial configuration is read from .env (configs/ingestion_worker_orchestration_config.py)\n"
            "and persisted into data/worker/worker_settings.json. Enforces a fail-closed 5-stage\n"
            "pre-flight gate (arXiv API, Kafka per KAFKA_ENABLED, MinIO, pgvector, SPECTER2)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/run_worker.py                   # Start continuous managed worker loop\n"
            "  python scripts/run_worker.py --once            # Execute exactly one gated cycle and exit\n"
            "  python scripts/run_worker.py --reset-from-env  # Reset worker_settings.json from .env and run\n"
            "  python scripts/run_worker.py --help            # Show CLI documentation\n"
        ),
    )
    parser.add_argument(
        "--once",
        action="store_true",
        default=False,
        help="Execute a single fail-closed ingestion cycle and exit.",
    )
    parser.add_argument(
        "--reset-from-env",
        action="store_true",
        default=False,
        help="Overwrite data/worker/worker_settings.json with initial .env defaults before starting.",
    )
    return parser


def _print_readiness_table(console: Console, container: PipelineDependencyInjectionContainer) -> bool:
    prober = container.get_pipeline_stage_readiness_prober()
    report = prober.probe_all_stages()

    table = Table(title="Pre-Flight 5-Stage Pipeline Readiness Probe", border_style="cyan")
    table.add_column("Stage", style="bold white")
    table.add_column("Target", style="dim")
    table.add_column("Status", justify="center")
    table.add_column("Latency", justify="right")
    table.add_column("Details", style="dim")

    for st in report.stages:
        if st.status == "UP":
            st_badge = "[bold green]UP[/bold green]"
        elif st.status == "SKIPPED":
            st_badge = "[yellow]SKIPPED[/yellow]"
        else:
            st_badge = "[bold red]DOWN[/bold red]"
        lat = f"{st.latency_ms:.1f} ms" if st.latency_ms is not None else "—"
        target = f"{st.target_host}:{st.target_port}" if st.target_port else st.target_host
        detail = st.error_message or "Connected"
        table.add_row(st.stage_id, target, st_badge, lat, detail)

    console.print(table)
    return report.is_ready


def main(argv: list[str] | None = None) -> int:
    """Run the standalone Managed Data Ingestion Worker."""
    args = build_parser().parse_args(argv)
    console = Console()

    container = PipelineDependencyInjectionContainer()
    state_repo = container.get_worker_state_repository()
    env_defaults = container.get_worker_env_defaults()
    worker_uc = container.build_managed_ingestion_worker_use_case()

    if args.reset_from_env:
        settings = state_repo.reset_settings_to_defaults(env_defaults)
        console.print("[yellow]Reset data/worker/worker_settings.json from .env defaults.[/yellow]")
    else:
        settings = state_repo.load_settings(env_defaults)

    pid = os.getpid()
    started_at = _utc_now().isoformat()

    console.print(
        Panel(
            f"[bold cyan]Standalone Managed Data Ingestion Worker[/bold cyan]\n"
            f"[dim]PID: {pid} • Config Source: {settings.config_source}[/dim]\n\n"
            f"[bold]Loop Interval:[/bold] [green]{settings.loop_interval_seconds}s[/green]\n"
            f"[bold]Paper Limit / Cycle:[/bold] [green]{settings.paper_limit}[/green]\n"
            f"[bold]Categories:[/bold] [cyan]{', '.join(settings.categories)}[/cyan]\n"
            f"[bold]SPECTER2 Vectorization:[/bold] [cyan]{'Enabled' if settings.run_vectorization else 'Disabled'}[/cyan]\n"
            f"[bold]State Directory:[/bold] [dim]{container.worker_config.state_dir}[/dim]",
            border_style="cyan",
            title="Data Ingestion Worker Startup",
        )
    )

    _print_readiness_table(console, container)

    if args.once:
        report = worker_uc.execute_cycle(settings, trigger_source="manual")
        style = "green" if report.status == "SUCCESS" else "red"
        console.print(
            f"[{style}]Single cycle '{report.cycle_id}' finished: {report.status} "
            f"(discovered={report.discovered_count}, downloaded={report.downloaded_count}, "
            f"structured={report.structured_count}, vectorized={report.vectorized_count})[/{style}]"
        )
        if report.error_message:
            console.print(f"[red]Reason: {report.error_message}[/red]")
        return 0 if report.status == "SUCCESS" else 1

    # Continuous daemon loop with graceful signal handling
    stop_requested = False

    def _handle_signal(signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True
        console.print(f"\n[yellow]Received signal {signum}. Shutting down worker cleanly...[/yellow]")

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    paused = False
    total_cycles = 0
    consecutive_failures = 0
    last_run_at: str | None = None
    blocked_reason: str | None = None
    next_run_dt = (
        _utc_now()
        if container.worker_config.run_on_startup
        else _utc_now() + timedelta(seconds=settings.loop_interval_seconds)
    )
    last_heartbeat_ts = 0.0
    heartbeat_interval = max(1.0, container.worker_config.heartbeat_interval_seconds)

    def _publish_state(
        lifecycle: str,
        active_cycle_id: str | None = None,
        next_dt: datetime | None = None,
        reason: str | None = None,
        online: bool = True,
    ) -> None:
        state_repo.save_runtime_state(
            IngestionWorkerRuntimeState(
                worker_online=online,
                pid=pid if online else None,
                lifecycle_status=lifecycle,
                active_cycle_id=active_cycle_id,
                started_at_utc=started_at,
                heartbeat_at_utc=_utc_now().isoformat(),
                last_run_at_utc=last_run_at,
                next_scheduled_run_at_utc=next_dt.isoformat() if (next_dt and online and not paused) else None,
                total_cycles_completed=total_cycles,
                consecutive_failures=consecutive_failures,
                blocked_reason=reason,
            )
        )

    _publish_state("IDLE", next_dt=next_run_dt)
    console.print("[dim]Worker loop active. Press Ctrl+C to stop cleanly.[/dim]")

    try:
        while not stop_requested:
            now_dt = _utc_now()
            now_mono = time.monotonic()

            # Reload settings dynamically so Web UI / API updates apply immediately
            latest_settings = state_repo.load_settings(env_defaults)
            if latest_settings.loop_interval_seconds != settings.loop_interval_seconds:
                console.print(
                    f"[cyan]Live settings update detected: interval {settings.loop_interval_seconds}s -> "
                    f"{latest_settings.loop_interval_seconds}s, paper_limit={latest_settings.paper_limit}[/cyan]"
                )
                next_run_dt = now_dt + timedelta(seconds=latest_settings.loop_interval_seconds)
            settings = latest_settings

            # Consume pending IPC commands from FastAPI
            manual_trigger_payload: dict | None = None
            for cmd in state_repo.pop_pending_commands():
                if cmd.action == "pause":
                    paused = True
                    console.print(f"[yellow]Worker PAUSED via command {cmd.command_id}.[/yellow]")
                    _publish_state("PAUSED", next_dt=None)
                elif cmd.action == "resume":
                    paused = False
                    next_run_dt = now_dt + timedelta(seconds=settings.loop_interval_seconds)
                    console.print(f"[green]Worker RESUMED via command {cmd.command_id}.[/green]")
                    _publish_state("IDLE", next_dt=next_run_dt)
                elif cmd.action == "trigger":
                    manual_trigger_payload = cmd.payload
                    console.print(f"[cyan]Manual cycle TRIGGERED via command {cmd.command_id}.[/cyan]")
                elif cmd.action == "reset_from_env":
                    settings = state_repo.reset_settings_to_defaults(env_defaults)
                    next_run_dt = now_dt + timedelta(seconds=settings.loop_interval_seconds)
                    console.print("[yellow]Worker settings reset to .env defaults via IPC.[/yellow]")

            should_run = False
            trigger_source = "scheduled"
            override_limit: int | None = None
            override_categories: list[str] | None = None

            if manual_trigger_payload is not None:
                should_run = True
                trigger_source = "manual"
                if "paper_limit" in manual_trigger_payload:
                    override_limit = int(manual_trigger_payload["paper_limit"])
                if "categories" in manual_trigger_payload:
                    override_categories = list(manual_trigger_payload["categories"])
            elif not paused and now_dt >= next_run_dt:
                should_run = True
                trigger_source = "scheduled"

            if should_run:
                _publish_state("RUNNING", active_cycle_id="initializing", next_dt=None)
                report = worker_uc.execute_cycle(
                    settings,
                    trigger_source=trigger_source,
                    override_paper_limit=override_limit,
                    override_categories=override_categories,
                )
                last_run_at = report.finished_at_utc or _utc_now().isoformat()
                total_cycles += 1

                if report.status == "SUCCESS":
                    consecutive_failures = 0
                    blocked_reason = None
                    console.print(
                        f"[green]✔ Cycle {report.cycle_id} SUCCESS ({report.duration_seconds}s) — "
                        f"discovered={report.discovered_count}, downloaded={report.downloaded_count}, "
                        f"structured={report.structured_count}, vectorized={report.vectorized_count}[/green]"
                    )
                elif report.status == "BLOCKED":
                    consecutive_failures += 1
                    blocked_reason = report.error_message
                    console.print(f"[bold red]✖ Cycle {report.cycle_id} BLOCKED: {report.error_message}[/bold red]")
                else:
                    consecutive_failures += 1
                    blocked_reason = report.error_message
                    console.print(f"[red]✖ Cycle {report.cycle_id} FAILED: {report.error_message}[/red]")

                next_run_dt = _utc_now() + timedelta(seconds=settings.loop_interval_seconds)
                next_status = "PAUSED" if paused else ("BLOCKED" if report.status == "BLOCKED" else "IDLE")
                _publish_state(next_status, active_cycle_id=None, next_dt=next_run_dt, reason=blocked_reason)
                last_heartbeat_ts = time.monotonic()

            elif (now_mono - last_heartbeat_ts) >= heartbeat_interval:
                _publish_state(
                    "PAUSED" if paused else ("BLOCKED" if blocked_reason else "IDLE"),
                    active_cycle_id=None,
                    next_dt=next_run_dt,
                    reason=blocked_reason,
                )
                last_heartbeat_ts = now_mono

            time.sleep(1.0)
    finally:
        _publish_state("OFFLINE", active_cycle_id=None, next_dt=None, reason="Worker stopped cleanly.", online=False)
        console.print("[green]Standalone worker stopped cleanly.[/green]")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
