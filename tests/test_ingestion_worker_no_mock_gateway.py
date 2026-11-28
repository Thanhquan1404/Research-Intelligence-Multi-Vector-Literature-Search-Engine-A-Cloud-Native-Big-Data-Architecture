"""FastAPI contract & Zero-Fallback gateway tests for /api/v1/worker/* endpoints."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from fastapi import HTTPException
from pydantic import ValidationError

from src.api.FastApiApplicationFactory import create_fastapi_app
from src.api.controller.v1.worker.WorkerControlEndpoint import (
    pause_worker_endpoint,
    resume_worker_endpoint,
    trigger_worker_cycle_endpoint,
)
from src.api.controller.v1.worker.WorkerOverviewEndpoint import (
    get_worker_overview_endpoint,
)
from src.api.controller.v1.worker.WorkerRunsEndpoint import get_worker_runs_endpoint
from src.api.controller.v1.worker.WorkerSettingsEndpoint import (
    get_worker_settings_endpoint,
    reset_worker_settings_endpoint,
    update_worker_settings_endpoint,
)
from src.api.controller.v1.worker.WorkerStatusEndpoint import get_worker_status_endpoint
from src.application.DTO.worker.WorkerSettingsRequestDTO import (
    WorkerSettingsRequestDTO,
)
from src.application.DTO.worker.WorkerTriggerRequestDTO import WorkerTriggerRequestDTO
from src.application.Features.worker.WorkerControlHandler import WorkerControlHandler
from src.application.Features.worker.WorkerOverviewHandler import WorkerOverviewHandler
from src.application.Features.worker.WorkerRunsHandler import WorkerRunsHandler
from src.application.Features.worker.WorkerSettingsHandler import WorkerSettingsHandler
from src.application.Features.worker.WorkerStatusHandler import WorkerStatusHandler
from src.domain.entities.ingestion_worker_state import (
    IngestionWorkerRuntimeState,
    IngestionWorkerSettings,
    PipelineReadinessReport,
    PipelineStageProbeResult,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)
from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
    JsonIngestionWorkerStateRepository,
)


class _ConfigurableProber(PipelineStageReadinessProberPort):
    def __init__(self, specter_up: bool = True) -> None:
        self.specter_up = specter_up

    def probe_all_stages(self) -> PipelineReadinessReport:
        now = datetime.now(timezone.utc).isoformat()
        stages = [
            PipelineStageProbeResult("arxiv_api", "export.arxiv.org", 443, "UP", 40.0, checked_at_utc=now),
            PipelineStageProbeResult("kafka", "localhost", 9092, "SKIPPED", None, checked_at_utc=now),
            PipelineStageProbeResult("minio", "100.124.35.38", 9000, "UP", 5.0, checked_at_utc=now),
            PipelineStageProbeResult("pgvector", "100.124.35.38", 6432, "UP", 4.0, checked_at_utc=now),
            PipelineStageProbeResult(
                "specter2",
                "100.110.42.27",
                9555,
                "UP" if self.specter_up else "DOWN",
                7.5 if self.specter_up else None,
                error_code=None if self.specter_up else "CONNECTION_REFUSED",
                error_message=None if self.specter_up else "SPECTER2 GPU daemon unreachable",
                checked_at_utc=now,
            ),
        ]
        failed = [s.stage_id for s in stages if s.status == "DOWN"]
        return PipelineReadinessReport(
            is_ready=len(failed) == 0,
            checked_at_utc=now,
            stages=stages,
            failed_stage_ids=failed,
        )


class IngestionWorkerNoMockGatewayTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = JsonIngestionWorkerStateRepository(state_dir=self._tmp.name)
        self.prober = _ConfigurableProber(specter_up=True)
        self.env_defaults = IngestionWorkerSettings(
            loop_interval_seconds=3600,
            paper_limit=25,
            categories=["cs.AI", "cs.LG", "cs.CL"],
            force_download=False,
            run_vectorization=True,
            config_source="env",
        )
        self.status_handler = WorkerStatusHandler(self.repo, self.prober)
        self.overview_handler = WorkerOverviewHandler(self.repo)
        self.runs_handler = WorkerRunsHandler(self.repo)
        self.settings_handler = WorkerSettingsHandler(self.repo, self.env_defaults)
        self.control_handler = WorkerControlHandler(self.repo, self.prober)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_fastapi_routes_unmount_airflow_and_mount_worker(self) -> None:
        app = create_fastapi_app()
        paths = set(app.openapi()["paths"].keys())
        for legacy in (
            "/api/v1/airflow/status",
            "/api/v1/airflow/overview",
            "/api/v1/airflow/runs",
            "/api/v1/airflow/settings",
            "/api/v1/airflow/trigger",
        ):
            self.assertNotIn(legacy, paths, f"Archived route still mounted: {legacy}")

        for expected in (
            "/api/v1/worker/status",
            "/api/v1/worker/overview",
            "/api/v1/worker/runs",
            "/api/v1/worker/settings",
            "/api/v1/worker/settings/reset",
            "/api/v1/worker/trigger",
            "/api/v1/worker/pause",
            "/api/v1/worker/resume",
        ):
            self.assertIn(expected, paths, f"Missing worker route: {expected}")

    def test_zero_fallback_on_empty_history_and_offline_worker(self) -> None:
        res_status = get_worker_status_endpoint(handler=self.status_handler)
        self.assertEqual(res_status.status_code, 200)
        assert res_status.data is not None
        self.assertFalse(res_status.data.runtime.worker_online)
        self.assertEqual(res_status.data.runtime.lifecycle_status, "OFFLINE")
        self.assertFalse(res_status.data.can_trigger)

        res_ov = get_worker_overview_endpoint(window="24h", handler=self.overview_handler)
        assert res_ov.data is not None
        self.assertEqual(res_ov.data.kpis.total_cycles, 0)
        self.assertIsNone(res_ov.data.kpis.success_rate_pct)
        self.assertIsNone(res_ov.data.kpis.avg_duration_seconds)
        self.assertEqual(res_ov.data.trend, [])

        res_runs = get_worker_runs_endpoint(limit=15, handler=self.runs_handler)
        assert res_runs.data is not None
        self.assertEqual(res_runs.data.runs, [])

    def test_trigger_rejected_with_http_503_when_specter2_is_down(self) -> None:
        self.prober.specter_up = False
        self.repo.save_runtime_state(
            IngestionWorkerRuntimeState(
                worker_online=True,
                pid=os.getpid(),
                lifecycle_status="IDLE",
                heartbeat_at_utc=datetime.now(timezone.utc).isoformat(),
            )
        )

        res_status = get_worker_status_endpoint(handler=self.status_handler)
        assert res_status.data is not None
        self.assertFalse(res_status.data.can_trigger)
        self.assertIn("specter2", res_status.data.readiness.failed_stage_ids)

        res_trig = trigger_worker_cycle_endpoint(request=None, handler=self.control_handler)
        self.assertEqual(res_trig.status_code, 503)
        body = json.loads(res_trig.body.decode("utf-8"))
        self.assertFalse(body["success"])
        self.assertEqual(body["data"]["rejection_code"], "PIPELINE_DEPENDENCY_OFFLINE")
        self.assertEqual([s["stage_id"] for s in body["data"]["failed_stages"]], ["specter2"])
        self.assertIsNone(body["data"]["failed_stages"][0]["latency_ms"])

    def test_trigger_pause_resume_accepted_when_worker_online_and_ready(self) -> None:
        self.prober.specter_up = True
        self.repo.save_runtime_state(
            IngestionWorkerRuntimeState(
                worker_online=True,
                pid=os.getpid(),
                lifecycle_status="IDLE",
                heartbeat_at_utc=datetime.now(timezone.utc).isoformat(),
            )
        )

        res_trig = trigger_worker_cycle_endpoint(
            request=WorkerTriggerRequestDTO(paper_limit=12),
            handler=self.control_handler,
        )
        self.assertEqual(res_trig.status_code, 202)
        body = json.loads(res_trig.body.decode("utf-8"))
        self.assertTrue(body["success"])
        self.assertTrue(body["data"]["accepted"])
        self.assertIsNotNone(body["data"]["command_id"])

        res_pause = pause_worker_endpoint(handler=self.control_handler)
        self.assertEqual(res_pause.status_code, 202)

        res_resume = resume_worker_endpoint(handler=self.control_handler)
        self.assertEqual(res_resume.status_code, 202)

    def test_settings_update_validation_and_env_reset(self) -> None:
        initial = get_worker_settings_endpoint(handler=self.settings_handler)
        assert initial.data is not None
        self.assertEqual(initial.data.config_source, "env")

        with self.assertRaises(HTTPException) as exc_info:
            update_worker_settings_endpoint(
                request=WorkerSettingsRequestDTO(
                    loop_interval_seconds=600,
                    paper_limit=25,
                    categories=["invalid category!"],
                ),
                handler=self.settings_handler,
            )
        self.assertEqual(exc_info.exception.status_code, 422)

        ok = update_worker_settings_endpoint(
            request=WorkerSettingsRequestDTO(
                loop_interval_seconds=900,
                paper_limit=15,
                categories=["cs.AI", "cs.CL"],
                run_vectorization=True,
            ),
            handler=self.settings_handler,
        )
        assert ok.data is not None
        self.assertEqual(ok.data.paper_limit, 15)
        self.assertEqual(ok.data.config_source, "runtime_override")

        reset = reset_worker_settings_endpoint(handler=self.settings_handler)
        assert reset.data is not None
        self.assertEqual(reset.data.loop_interval_seconds, 3600)
        self.assertEqual(reset.data.paper_limit, 25)
        self.assertEqual(reset.data.config_source, "env")

    def test_paper_limit_capped_at_50(self) -> None:
        with self.assertRaises(ValidationError):
            WorkerSettingsRequestDTO(
                loop_interval_seconds=3600,
                paper_limit=51,
                categories=["cs.AI"],
            )
        with self.assertRaises(ValidationError):
            WorkerTriggerRequestDTO(paper_limit=100)
        ok_max = WorkerSettingsRequestDTO(
            loop_interval_seconds=3600,
            paper_limit=50,
            categories=["cs.AI"],
        )
        self.assertEqual(ok_max.paper_limit, 50)
        reloaded = IngestionWorkerSettings.from_dict({"paper_limit": 100})
        self.assertEqual(reloaded.paper_limit, 50)


if __name__ == "__main__":
    unittest.main()
