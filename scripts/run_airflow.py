#!/usr/bin/env python3
"""Zero-parameter CLI runner for Apache Airflow on Node A (Local M3 Host).

Starts and manages Airflow Webserver (port 8088) and Scheduler as local
worker executor. Follows Rule 5 zero-parameter execution convention.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

# [ARCHIVED: Apache Airflow Deactivated]
# Auto-re-exec into .venv-airflow is disabled; Airflow has been replaced by the
# standalone Managed Data Ingestion Worker (python scripts/run_worker.py).
# _project_root = Path(__file__).resolve().parent.parent
# _venv_python = _project_root / ".venv-airflow" / "bin" / "python"
# if _venv_python.exists() and Path(sys.executable).resolve() != _venv_python.resolve():
#     os.execv(str(_venv_python), [str(_venv_python), *sys.argv])

import urllib.error
import urllib.request

try:
    import environment_bootstrap  # Ensures project root & src/ are on sys.path
except ModuleNotFoundError:
    from scripts import environment_bootstrap

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

PROJECT_ROOT = environment_bootstrap.PROJECT_ROOT
AIRFLOW_HOME = PROJECT_ROOT / "data" / "airflow"
RUN_DIR = AIRFLOW_HOME / "run"
VENV_AIRFLOW_BIN = PROJECT_ROOT / ".venv-airflow" / "bin"
AIRFLOW_BIN = VENV_AIRFLOW_BIN / "airflow"

WEBSERVER_PID_FILE = RUN_DIR / "webserver.pid"
SCHEDULER_PID_FILE = RUN_DIR / "scheduler.pid"

WEBSERVER_PORT = 8088
HEALTH_URL = f"http://127.0.0.1:{WEBSERVER_PORT}/health"


def _build_env() -> dict[str, str]:
    """Construct environment variables required for Airflow execution."""
    env = os.environ.copy()
    env["AIRFLOW_HOME"] = str(AIRFLOW_HOME)
    env["AIRFLOW__CORE__DAGS_FOLDER"] = str(PROJECT_ROOT / "orchestration" / "airflow" / "dags")
    env["AIRFLOW__CORE__LOAD_EXAMPLES"] = "False"
    env["AIRFLOW__WEBSERVER__WEB_SERVER_PORT"] = str(WEBSERVER_PORT)
    env["PYTHONPATH"] = f"{PROJECT_ROOT}:{PROJECT_ROOT / 'src'}:{PROJECT_ROOT / 'configs'}:{env.get('PYTHONPATH', '')}"
    env["PATH"] = f"{VENV_AIRFLOW_BIN}:{env.get('PATH', '')}"
    return env


def _is_pid_alive(pid: int) -> bool:
    """Check if process with PID is currently alive."""
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_pid(pid_file: Path) -> int | None:
    """Read PID from file if exists and process is alive."""
    if not pid_file.exists():
        return None
    try:
        pid = int(pid_file.read_text().strip())
        if _is_pid_alive(pid):
            return pid
    except (ValueError, OSError):
        pass
    return None


def _check_http_health() -> tuple[bool, dict[str, str]]:
    """Check Airflow REST API health endpoint."""
    try:
        req = urllib.request.Request(HEALTH_URL, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            if resp.status == 200:
                import json
                data = json.loads(resp.read().decode("utf-8"))
                sched_status = data.get("scheduler", {}).get("status", "unknown")
                meta_status = data.get("metadatabase", {}).get("status", "unknown")
                return True, {"scheduler": sched_status, "metadatabase": meta_status}
    except Exception:
        pass
    return False, {"scheduler": "offline", "metadatabase": "offline"}


def stop_airflow(console: Console) -> int:
    """Cleanly stop running Airflow processes."""
    stopped = False
    for name, pid_file in [("Webserver", WEBSERVER_PID_FILE), ("Scheduler", SCHEDULER_PID_FILE)]:
        pid = _read_pid(pid_file)
        if pid:
            console.print(f"[yellow]Sending SIGTERM to {name} (PID: {pid})...[/yellow]")
            try:
                os.kill(pid, signal.SIGTERM)
                # Wait briefly
                for _ in range(10):
                    time.sleep(0.3)
                    if not _is_pid_alive(pid):
                        break
                if _is_pid_alive(pid):
                    os.kill(pid, signal.SIGKILL)
                stopped = True
            except OSError as e:
                console.print(f"[red]Error stopping {name}: {e}[/red]")
        if pid_file.exists():
            pid_file.unlink(missing_ok=True)

    # Also clean up gunicorn airflow-webserver.pid if left by airflow
    gunicorn_pid = AIRFLOW_HOME / "airflow-webserver.pid"
    if gunicorn_pid.exists():
        try:
            pid = int(gunicorn_pid.read_text().strip())
            if _is_pid_alive(pid):
                os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
        gunicorn_pid.unlink(missing_ok=True)

    if stopped:
        console.print("[green]Airflow services stopped successfully.[/green]")
    else:
        console.print("[dim]No running Airflow services detected.[/dim]")
    return 0


def print_status(console: Console) -> int:
    """Print current Airflow system status."""
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    web_pid = _read_pid(WEBSERVER_PID_FILE)
    sched_pid = _read_pid(SCHEDULER_PID_FILE)
    http_healthy, health_data = _check_http_health()

    table = Table(title="Airflow Runtime Status (Node A — Local M3 Host)")
    table.add_column("Component", style="cyan bold")
    table.add_column("Status", style="green")
    table.add_column("Details", style="dim")

    # Webserver
    if web_pid:
        table.add_row("Webserver", "[green]RUNNING[/green]", f"PID: {web_pid} • Port: {WEBSERVER_PORT}")
    else:
        table.add_row("Webserver", "[red]STOPPED[/red]", f"Port: {WEBSERVER_PORT}")

    # Scheduler / Worker
    if sched_pid:
        table.add_row("Scheduler & Worker", "[green]RUNNING[/green]", f"PID: {sched_pid} • Local Executor")
    else:
        table.add_row("Scheduler & Worker", "[red]STOPPED[/red]", "Local Executor on Node A")

    # Health API
    if http_healthy:
        table.add_row(
            "Health Probes",
            "[green]HEALTHY[/green]",
            f"Scheduler: {health_data.get('scheduler')} • Metastore: {health_data.get('metadatabase')}",
        )
    else:
        table.add_row("Health Probes", "[yellow]UNREACHABLE[/yellow]", f"GET {HEALTH_URL}")

    console.print(table)
    return 0 if (web_pid and sched_pid and http_healthy) else 1


def start_airflow(
    console: Console,
    run_webserver: bool = True,
    run_scheduler: bool = True,
    daemon: bool = False,
) -> int:
    """Start Airflow Webserver and Scheduler."""
    if not AIRFLOW_BIN.exists():
        console.print(
            f"[bold red]Error:[/bold red] Airflow binary not found at {AIRFLOW_BIN}.\n"
            f"Ensure `.venv-airflow` is installed."
        )
        return 1

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    env = _build_env()

    # Pre-check webserver
    web_pid = _read_pid(WEBSERVER_PID_FILE)
    sched_pid = _read_pid(SCHEDULER_PID_FILE)

    if run_webserver and web_pid:
        console.print(f"[yellow]Webserver is already running (PID: {web_pid}).[/yellow]")
        run_webserver = False

    if run_scheduler and sched_pid:
        console.print(f"[yellow]Scheduler is already running (PID: {sched_pid}).[/yellow]")
        run_scheduler = False

    if not run_webserver and not run_scheduler:
        console.print("[green]All requested Airflow components are already running.[/green]")
        return print_status(console)

    console.print(
        Panel(
            f"[bold cyan]Apache Airflow Local Orchestrator & Worker[/bold cyan]\n"
            f"[dim]Node A (Local M3 Host) • Dedicated Workload Brain[/dim]\n\n"
            f"[bold]Webserver Port:[/bold] [green]{WEBSERVER_PORT}[/green]\n"
            f"[bold]Airflow Home:[/bold] [dim]{AIRFLOW_HOME}[/dim]\n"
            f"[bold]DAGs Folder:[/bold] [dim]{AIRFLOW_HOME / 'dags'}[/dim]\n"
            f"[bold]Local Worker:[/bold] [green]Active on macbook-air-cua-quan.local[/green]\n"
            f"[bold]Storage Target:[/bold] [cyan]Node B (100.124.35.38) MinIO S3 Lake[/cyan]",
            border_style="cyan",
            title="🚀 Airflow Startup",
        )
    )

    processes: list[subprocess.Popen] = []

    try:
        if run_webserver:
            web_log = open(AIRFLOW_HOME / "webserver.log", "a")
            web_proc = subprocess.Popen(
                [str(AIRFLOW_BIN), "webserver", "--port", str(WEBSERVER_PORT)],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=web_log,
                stderr=subprocess.STDOUT,
                preexec_fn=os.setsid if daemon else None,
            )
            WEBSERVER_PID_FILE.write_text(str(web_proc.pid))
            processes.append(web_proc)
            console.print(f"[green]✔ Webserver started (PID: {web_proc.pid})[/green]")

        if run_scheduler:
            sched_log = open(AIRFLOW_HOME / "scheduler.log", "a")
            sched_proc = subprocess.Popen(
                [str(AIRFLOW_BIN), "scheduler"],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=sched_log,
                stderr=subprocess.STDOUT,
                preexec_fn=os.setsid if daemon else None,
            )
            SCHEDULER_PID_FILE.write_text(str(sched_proc.pid))
            processes.append(sched_proc)
            console.print(f"[green]✔ Scheduler & Local Worker started (PID: {sched_proc.pid})[/green]")

        if daemon:
            console.print("[dim]Processes running in background. Use --status to check or --stop to terminate.[/dim]")
            # Wait up to 10s for health check
            console.print("[dim]Waiting for health check probe...[/dim]")
            for _ in range(15):
                time.sleep(1.0)
                healthy, _ = _check_http_health()
                if healthy:
                    console.print("[bold green]✔ Airflow Webserver & Scheduler are Healthy![/bold green]")
                    break
            return 0

        # Foreground mode: supervise processes
        console.print("[dim]Running in foreground. Press Ctrl+C to terminate cleanly.[/dim]")
        while True:
            time.sleep(1.0)
            for p in processes:
                if p.poll() is not None:
                    console.print(f"[red]Process PID {p.pid} exited with code {p.returncode}[/red]")
                    return 1

    except KeyboardInterrupt:
        console.print("\n[yellow]KeyboardInterrupt received. Stopping Airflow services...[/yellow]")
        return stop_airflow(console)
    except Exception as e:
        console.print(f"[bold red]Startup failed:[/bold red] {e}")
        stop_airflow(console)
        return 1


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for Airflow runner."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter CLI runner for Apache Airflow Webserver and Local Worker. "
            "Manages Airflow daemon processes on Node A (Local M3 Host) targeting Node B MinIO."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/run_airflow.py                 # Start Webserver & Scheduler (foreground)\n"
            "  python scripts/run_airflow.py --daemon        # Start Webserver & Scheduler in background\n"
            "  python scripts/run_airflow.py --status        # Check health and running PIDs\n"
            "  python scripts/run_airflow.py --stop          # Cleanly stop all running Airflow processes\n"
            "  python scripts/run_airflow.py --webserver     # Start only the webserver\n"
            "  python scripts/run_airflow.py --scheduler     # Start only the scheduler / local worker\n"
            "  python scripts/run_airflow.py --help          # Show this help documentation\n"
        ),
    )
    parser.add_argument(
        "--status",
        action="store_true",
        default=False,
        help="Display operational health and running PIDs.",
    )
    parser.add_argument(
        "--stop",
        action="store_true",
        default=False,
        help="Cleanly stop active Airflow Webserver and Scheduler processes.",
    )
    parser.add_argument(
        "--daemon",
        "-d",
        action="store_true",
        default=False,
        help="Run processes detached in the background.",
    )
    parser.add_argument(
        "--webserver",
        action="store_true",
        default=False,
        help="Start only the Airflow Webserver.",
    )
    parser.add_argument(
        "--scheduler",
        action="store_true",
        default=False,
        help="Start only the Airflow Scheduler / Local Worker.",
    )
    return parser


def main() -> int:
    """Main CLI entrypoint (ARCHIVED — Airflow deactivated)."""
    parser = build_parser()
    parser.parse_args()
    console = Console()
    console.print(
        Panel(
            "[bold yellow]Apache Airflow Orchestrator Is Archived / Deactivated[/bold yellow]\n\n"
            "Data ingestion scheduling and pipeline execution have migrated to the\n"
            "standalone Managed Data Ingestion Worker.\n\n"
            "[bold cyan]Use instead:[/bold cyan]\n"
            "  python scripts/run_worker.py                 # Start continuous worker loop\n"
            "  python scripts/run_worker.py --once          # Execute one pre-flight gated cycle\n"
            "  python scripts/run_worker.py --reset-from-env  # Reset settings from .env\n"
            "  python scripts/run_worker.py --help          # Show full CLI documentation",
            border_style="yellow",
            title="ARCHIVED: Airflow Runner",
        )
    )
    return 0

    # --- Historical Airflow Runner Logic (Commented Out / Preserved for Reference) ---
    # if args.status:
    #     return print_status(console)
    # if args.stop:
    #     return stop_airflow(console)
    # run_webserver = True
    # run_scheduler = True
    # if args.webserver and not args.scheduler:
    #     run_scheduler = False
    # elif args.scheduler and not args.webserver:
    #     run_webserver = False
    # return start_airflow(
    #     console=console,
    #     run_webserver=run_webserver,
    #     run_scheduler=run_scheduler,
    #     daemon=args.daemon,
    # )


if __name__ == "__main__":
    sys.exit(main())
