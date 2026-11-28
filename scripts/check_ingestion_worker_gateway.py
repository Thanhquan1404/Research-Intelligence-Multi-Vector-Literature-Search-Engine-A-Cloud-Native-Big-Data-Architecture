#!/usr/bin/env python3
"""Zero-parameter CLI verification gateway for Managed Data Ingestion Worker endpoints.

Enforces Zero-Fallback Policy & Fail-Closed Pipeline Contract:
  - Validates that down stages (e.g., SPECTER2, MinIO, pgvector, Kafka) strictly return
    status='DOWN' and latency_ms=None (never synthetic latencies).
  - Validates that POST /api/v1/worker/trigger strictly returns HTTP 503 with structured
    failed_stages when any required stage is unavailable or worker process is offline.
  - Validates that empty cycle history returns 0 / None KPIs and [] runs (zero mock data).
  - Validates that all archived /api/v1/airflow/* endpoints are unmounted from FastAPI.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402

from src.api.FastApiApplicationFactory import create_fastapi_app  # noqa: E402
from src.api.controller.v1.worker.WorkerControlEndpoint import (  # noqa: E402
    trigger_worker_cycle_endpoint,
)
from src.api.controller.v1.worker.WorkerOverviewEndpoint import (  # noqa: E402
    get_worker_overview_endpoint,
)
from src.api.controller.v1.worker.WorkerRunsEndpoint import (  # noqa: E402
    get_worker_runs_endpoint,
)
from src.api.controller.v1.worker.WorkerSettingsEndpoint import (  # noqa: E402
    reset_worker_settings_endpoint,
    update_worker_settings_endpoint,
)
from src.api.controller.v1.worker.WorkerStatusEndpoint import (  # noqa: E402
    get_worker_status_endpoint,
)
from src.application.DTO.worker.WorkerSettingsRequestDTO import (  # noqa: E402
    WorkerSettingsRequestDTO,
)
from src.application.Features.worker.WorkerControlHandler import (  # noqa: E402
    WorkerControlHandler,
)
from src.application.Features.worker.WorkerOverviewHandler import (  # noqa: E402
    WorkerOverviewHandler,
)
from src.application.Features.worker.WorkerRunsHandler import (  # noqa: E402
    WorkerRunsHandler,
)
from src.application.Features.worker.WorkerSettingsHandler import (  # noqa: E402
    WorkerSettingsHandler,
)
from src.application.Features.worker.WorkerStatusHandler import (  # noqa: E402
    WorkerStatusHandler,
)
from src.domain.entities.ingestion_worker_state import (  # noqa: E402
    IngestionWorkerSettings,
    PipelineReadinessReport,
    PipelineStageProbeResult,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (  # noqa: E402
    PipelineStageReadinessProberPort,
)
from src.infrastructure.adapters.pipeline_stage_readiness_prober_adapter import (  # noqa: E402
    PipelineStageReadinessProberAdapter,
)
from src.infrastructure.repositories.json_ingestion_worker_state_repository import (  # noqa: E402
    JsonIngestionWorkerStateRepository,
)


class _FaultInjectedStageProber(PipelineStageReadinessProberPort):
    """Simulates SPECTER2 offline while other stages are UP to test fail-closed gating."""

    def probe_all_stages(self) -> PipelineReadinessReport:
        now = datetime.now(timezone.utc).isoformat()
        stages = [
            PipelineStageProbeResult("arxiv_api", "export.arxiv.org", 443, "UP", 42.1, checked_at_utc=now),
            PipelineStageProbeResult("kafka", "localhost", 9092, "UP", 4.5, checked_at_utc=now),
            PipelineStageProbeResult("minio", "100.124.35.38", 9000, "UP", 8.2, checked_at_utc=now),
            PipelineStageProbeResult("pgvector", "100.124.35.38", 6432, "UP", 6.4, checked_at_utc=now),
            PipelineStageProbeResult(
                "specter2",
                "100.110.42.27",
                9555,
                "DOWN",
                None,
                error_code="CONNECTION_REFUSED",
                error_message="Simulated SPECTER2 GPU daemon offline",
                checked_at_utc=now,
            ),
        ]
        return PipelineReadinessReport(
            is_ready=False,
            checked_at_utc=now,
            stages=stages,
            failed_stage_ids=["specter2"],
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check_ingestion_worker_gateway.py",
        description=(
            "Qualified verification gateway for Managed Data Ingestion Worker API contracts.\n"
            "Verifies live 5-stage readiness probes, simulated SPECTER2 offline HTTP 503 rejection,\n"
            "zero-fallback nullability, and Airflow endpoint deactivation."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/check_ingestion_worker_gateway.py\n"
            "  python scripts/check_ingestion_worker_gateway.py --simulate-offline\n"
            "  python scripts/check_ingestion_worker_gateway.py --help\n"
        ),
    )
    parser.add_argument(
        "--simulate-offline",
        action="store_true",
        default=False,
        help="Run only simulated offline fault-injection and zero-fallback contract checks.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    console = Console()
    console.print(
        Panel(
            "[bold cyan]Data Ingestion Worker — Qualified API Contract & Zero-Fallback Gateway[/bold cyan]\n"
            "[dim]Verifies 5-Stage Fail-Closed Gating, Strict Nullability, and Airflow Archival[/dim]",
            border_style="cyan",
        )
    )

    failures: list[str] = []

    # Stage 1: Live 5-Stage Readiness Probe
    if not args.simulate_offline:
        console.print("\n[bold yellow]Stage 1: Active Live 5-Stage Pipeline Probes[/bold yellow]")
        live_prober = PipelineStageReadinessProberAdapter()
        report = live_prober.probe_all_stages()
        live_table = Table(title="Live Pipeline Stage Readiness", border_style="blue")
        live_table.add_column("Stage", style="bold cyan")
        live_table.add_column("Target", style="white")
        live_table.add_column("Status", justify="center")
        live_table.add_column("Latency", justify="right")
        live_table.add_column("Error", style="dim")

        for st in report.stages:
            badge = (
                "[green]UP[/green]"
                if st.status == "UP"
                else "[yellow]SKIPPED[/yellow]"
                if st.status == "SKIPPED"
                else "[red]DOWN[/red]"
            )
            lat = f"{st.latency_ms:.1f} ms" if st.latency_ms is not None else "null"
            if st.status in ("DOWN", "SKIPPED") and st.latency_ms is not None:
                failures.append(
                    f"Live stage {st.stage_id} is {st.status} but returned non-null latency: {st.latency_ms}"
                )
            live_table.add_row(
                st.stage_id,
                f"{st.target_host}:{st.target_port}",
                badge,
                lat,
                st.error_message or "—",
            )
        console.print(live_table)

    # Stage 2: Simulated Offline Fault Injection & Contract Verification
    console.print("\n[bold yellow]Stage 2: Fail-Closed Contract & Zero-Fallback Verification[/bold yellow]")
    with tempfile.TemporaryDirectory() as tmp_dir:
        repo = JsonIngestionWorkerStateRepository(state_dir=tmp_dir)
        fault_prober = _FaultInjectedStageProber()
        env_defaults = IngestionWorkerSettings(
            loop_interval_seconds=1800,
            paper_limit=20,
            categories=["cs.AI", "cs.LG"],
            force_download=False,
            run_vectorization=True,
            config_source="env",
        )

        status_handler = WorkerStatusHandler(repo, fault_prober)
        overview_handler = WorkerOverviewHandler(repo)
        runs_handler = WorkerRunsHandler(repo)
        settings_handler = WorkerSettingsHandler(repo, env_defaults)
        control_handler = WorkerControlHandler(repo, fault_prober)

        check_table = Table(title="Qualified Gateway Invariants", border_style="magenta")
        check_table.add_column("Invariant", style="bold white")
        check_table.add_column("Expected", style="cyan")
        check_table.add_column("Actual", style="dim")
        check_table.add_column("Verdict", justify="center")

        def verify(name: str, expected: str, actual: str, ok: bool) -> None:
            check_table.add_row(
                name,
                expected,
                actual,
                "[bold green]PASS[/bold green]" if ok else "[bold red]FAIL[/bold red]",
            )
            if not ok:
                failures.append(f"{name}: expected {expected}, got {actual}")

        # 1. GET /api/v1/worker/status
        res_status = get_worker_status_endpoint(handler=status_handler)
        assert res_status.data is not None
        verify("GET /worker/status HTTP", "200", str(res_status.status_code), res_status.status_code == 200)
        verify("can_trigger when SPECTER2 DOWN", "False", str(res_status.data.can_trigger), res_status.data.can_trigger is False)
        verify("worker_online when stopped", "False", str(res_status.data.runtime.worker_online), res_status.data.runtime.worker_online is False)
        specter_stage = next(s for s in res_status.data.readiness.stages if s.stage_id == "specter2")
        verify("SPECTER2 down latency nullability", "None", str(specter_stage.latency_ms), specter_stage.latency_ms is None)

        # 2. POST /api/v1/worker/trigger -> HTTP 503 contract rejection
        res_trigger = trigger_worker_cycle_endpoint(request=None, handler=control_handler)
        body_trigger = json.loads(res_trigger.body.decode("utf-8"))
        verify("POST /worker/trigger HTTP on SPECTER2 DOWN", "503", str(res_trigger.status_code), res_trigger.status_code == 503)
        verify("Trigger envelope success=False", "False", str(body_trigger["success"]), body_trigger["success"] is False)
        verify(
            "Trigger rejection_code",
            "PIPELINE_DEPENDENCY_OFFLINE",
            str(body_trigger["data"]["rejection_code"]),
            body_trigger["data"]["rejection_code"] == "PIPELINE_DEPENDENCY_OFFLINE",
        )
        failed_ids = [s["stage_id"] for s in body_trigger["data"]["failed_stages"]]
        verify("Trigger failed_stages includes specter2", "['specter2']", str(failed_ids), failed_ids == ["specter2"])

        # 3. GET /api/v1/worker/overview & /runs -> zero mock fallback
        res_overview = get_worker_overview_endpoint(window="24h", handler=overview_handler)
        assert res_overview.data is not None
        ov_kpis = res_overview.data.kpis
        verify("Empty overview total_cycles", "0", str(ov_kpis.total_cycles), ov_kpis.total_cycles == 0)
        verify("Empty overview success_rate_pct", "None", str(ov_kpis.success_rate_pct), ov_kpis.success_rate_pct is None)
        res_runs = get_worker_runs_endpoint(limit=15, handler=runs_handler)
        assert res_runs.data is not None
        verify("Empty runs list", "0", str(len(res_runs.data.runs)), len(res_runs.data.runs) == 0)

        # 4. Settings persistence & reset to .env
        res_put = update_worker_settings_endpoint(
            request=WorkerSettingsRequestDTO(loop_interval_seconds=900, paper_limit=15),
            handler=settings_handler,
        )
        assert res_put.data is not None
        verify(
            "PUT /worker/settings persisted",
            "900/15",
            f"{res_put.data.loop_interval_seconds}/{res_put.data.paper_limit}",
            res_put.status_code == 200 and res_put.data.paper_limit == 15,
        )
        res_reset = reset_worker_settings_endpoint(handler=settings_handler)
        assert res_reset.data is not None
        verify(
            "POST /worker/settings/reset -> .env",
            "1800/20/env",
            f"{res_reset.data.loop_interval_seconds}/{res_reset.data.paper_limit}/{res_reset.data.config_source}",
            res_reset.data.loop_interval_seconds == 1800 and res_reset.data.config_source == "env",
        )

        # 5. FastAPI OpenAPI route table: Airflow unmounted, Worker mounted
        app = create_fastapi_app()
        route_paths = set(app.openapi()["paths"].keys())
        airflow_routes = sorted(p for p in route_paths if "/airflow" in p)
        verify("Archived /api/v1/airflow/* routes mounted", "[]", str(airflow_routes), len(airflow_routes) == 0)
        worker_routes = sorted(p for p in route_paths if "/worker" in p)
        verify("Active /api/v1/worker/* routes count", ">=7", str(len(worker_routes)), len(worker_routes) >= 7)

        console.print(check_table)

    if failures:
        console.print(
            Panel(
                "[bold red]INGESTION WORKER GATEWAY FAILED[/bold red]\n"
                + "\n".join(f"[red]• {f}[/red]" for f in failures),
                border_style="red",
            )
        )
        return 1

    console.print(
        Panel(
            "[bold green]ALL QUALIFIED GATEWAY CHECKS PASSED: 100% Zero-Fallback & Fail-Closed Compliance[/bold green]",
            border_style="green",
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
