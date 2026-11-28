"""Unit tests for Managed Data Ingestion Worker config, IPC repo, and fail-closed use case."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from configs.ingestion_worker_orchestration_config import (
    IngestionWorkerOrchestrationConfig,
)
from src.application.stations.pipeline_station_protocol import StationResult
from src.application.use_cases.run_managed_ingestion_worker_use_case import (
    RunManagedIngestionWorkerUseCase,
)
from src.domain.entities.ingestion_worker_state import (
    IngestionWorkerRuntimeState,
    IngestionWorkerSettings,
    PipelineReadinessReport,
    PipelineStageProbeResult,
    WorkerControlCommand,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)
from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
    JsonIngestionWorkerStateRepository,
)


class _StubProber(PipelineStageReadinessProberPort):
    def __init__(self, ready: bool = True, failed_stage: str = "specter2") -> None:
        self._ready = ready
        self._failed_stage = failed_stage

    def probe_all_stages(self) -> PipelineReadinessReport:
        now = datetime.now(timezone.utc).isoformat()
        if self._ready:
            stages = [
                PipelineStageProbeResult("arxiv_api", "export.arxiv.org", 443, "UP", 30.0, checked_at_utc=now),
                PipelineStageProbeResult("kafka", "localhost", 9092, "SKIPPED", None, checked_at_utc=now),
                PipelineStageProbeResult("minio", "127.0.0.1", 9000, "UP", 3.0, checked_at_utc=now),
                PipelineStageProbeResult("pgvector", "127.0.0.1", 5432, "UP", 2.0, checked_at_utc=now),
                PipelineStageProbeResult("specter2", "127.0.0.1", 9555, "UP", 5.0, checked_at_utc=now),
            ]
            return PipelineReadinessReport(is_ready=True, checked_at_utc=now, stages=stages, failed_stage_ids=[])

        stages = [
            PipelineStageProbeResult("arxiv_api", "export.arxiv.org", 443, "UP", 30.0, checked_at_utc=now),
            PipelineStageProbeResult(
                self._failed_stage,
                "100.110.42.27",
                9555,
                "DOWN",
                None,
                error_code="CONNECTION_REFUSED",
                error_message="Simulated stage offline",
                checked_at_utc=now,
            ),
        ]
        return PipelineReadinessReport(
            is_ready=False,
            checked_at_utc=now,
            stages=stages,
            failed_stage_ids=[self._failed_stage],
        )


class _FakePipelineUseCase:
    def __init__(self, should_fail: bool = False) -> None:
        self.executed = False
        self._should_fail = should_fail

    def execute(self) -> dict:
        self.executed = True
        if self._should_fail:
            return {
                "status": "FAIL",
                "error": "Simulated ingestion error",
                "station_results": [StationResult("ingest", "FAIL", error="Simulated ingestion error")],
            }
        return {
            "status": "OK",
            "station_results": [
                StationResult("health", "OK"),
                StationResult("ingest", "OK", details={"discovered_count": 5, "downloaded_count": 5}),
                StationResult("structuring", "OK", details={"summary": {"total_processed": 5}}),
                StationResult("audit", "OK"),
            ],
        }


class _FakeVectorizationUseCase:
    def __init__(self) -> None:
        self.executed = False

    def execute(self) -> dict:
        self.executed = True
        return {
            "status": "OK",
            "station": "arxiv_paper_vectorization_station",
            "details": {"papers_vectorized": 5},
            "error": None,
        }


class ManagedIngestionWorkerTests(unittest.TestCase):
    def test_config_from_env_parses_initial_values(self) -> None:
        env = {
            "INGESTION_WORKER_LOOP_INTERVAL_SECONDS": "1200",
            "INGESTION_WORKER_PAPER_LIMIT": "40",
            "INGESTION_WORKER_CATEGORIES": "cs.AI, cs.CV",
            "INGESTION_WORKER_RUN_VECTORIZATION": "true",
        }
        with patch.dict(os.environ, env, clear=False):
            cfg = IngestionWorkerOrchestrationConfig.from_env()
        self.assertEqual(cfg.loop_interval_seconds, 1200)
        self.assertEqual(cfg.paper_limit, 40)
        self.assertEqual(cfg.categories, ("cs.AI", "cs.CV"))
        self.assertTrue(cfg.run_vectorization)

    def test_json_repo_seeds_from_env_persists_overrides_and_resets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonIngestionWorkerStateRepository(state_dir=tmp)
            defaults = IngestionWorkerSettings(
                loop_interval_seconds=1800,
                paper_limit=20,
                categories=["cs.AI", "cs.LG"],
                config_source="env",
            )
            loaded = repo.load_settings(defaults)
            self.assertEqual(loaded.loop_interval_seconds, 1800)
            self.assertEqual(loaded.config_source, "env")

            updated = repo.save_settings(
                IngestionWorkerSettings(
                    loop_interval_seconds=600,
                    paper_limit=10,
                    categories=["cs.CL"],
                    config_source="runtime_override",
                )
            )
            self.assertEqual(updated.paper_limit, 10)
            self.assertEqual(repo.load_settings(defaults).loop_interval_seconds, 600)

            reset = repo.reset_settings_to_defaults(defaults)
            self.assertEqual(reset.loop_interval_seconds, 1800)
            self.assertEqual(reset.paper_limit, 20)
            self.assertEqual(reset.config_source, "env")

    def test_json_repo_runtime_state_detects_stale_heartbeat_as_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonIngestionWorkerStateRepository(
                state_dir=tmp,
                heartbeat_stale_threshold_seconds=10.0,
            )
            # Fresh heartbeat with current live PID -> ONLINE
            repo.save_runtime_state(
                IngestionWorkerRuntimeState(
                    worker_online=True,
                    pid=os.getpid(),
                    lifecycle_status="IDLE",
                    heartbeat_at_utc=datetime.now(timezone.utc).isoformat(),
                )
            )
            live = repo.load_runtime_state()
            self.assertTrue(live.worker_online)
            self.assertEqual(live.lifecycle_status, "IDLE")

            # Stale heartbeat -> OFFLINE
            stale_ts = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
            repo.save_runtime_state(
                IngestionWorkerRuntimeState(
                    worker_online=True,
                    pid=os.getpid(),
                    lifecycle_status="IDLE",
                    heartbeat_at_utc=stale_ts,
                )
            )
            stale = repo.load_runtime_state()
            self.assertFalse(stale.worker_online)
            self.assertEqual(stale.lifecycle_status, "OFFLINE")

    def test_json_repo_command_queue_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonIngestionWorkerStateRepository(state_dir=tmp)
            repo.enqueue_command(
                WorkerControlCommand(
                    command_id="cmd-1",
                    action="trigger",
                    created_at_utc=datetime.now(timezone.utc).isoformat(),
                    payload={"paper_limit": 15},
                )
            )
            popped = repo.pop_pending_commands()
            self.assertEqual(len(popped), 1)
            self.assertEqual(popped[0].action, "trigger")
            self.assertEqual(repo.pop_pending_commands(), [])

    def test_use_case_blocks_execution_when_specter2_is_down(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonIngestionWorkerStateRepository(state_dir=tmp)
            fake_pipe = _FakePipelineUseCase()
            fake_vec = _FakeVectorizationUseCase()
            uc = RunManagedIngestionWorkerUseCase(
                readiness_prober=_StubProber(ready=False, failed_stage="specter2"),
                state_repository=repo,
                pipeline_factory=lambda limit, cats, force, rid: fake_pipe,
                vectorization_factory=lambda limit: fake_vec,
            )
            report = uc.execute_cycle(IngestionWorkerSettings(paper_limit=10, run_vectorization=True))
            self.assertEqual(report.status, "BLOCKED")
            self.assertIn("specter2", report.failed_stage_ids)
            self.assertFalse(fake_pipe.executed)
            self.assertFalse(fake_vec.executed)
            self.assertEqual(len(repo.list_recent_cycles()), 1)

    def test_use_case_executes_stations_and_vectorization_when_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonIngestionWorkerStateRepository(state_dir=tmp)
            fake_pipe = _FakePipelineUseCase()
            fake_vec = _FakeVectorizationUseCase()
            uc = RunManagedIngestionWorkerUseCase(
                readiness_prober=_StubProber(ready=True),
                state_repository=repo,
                pipeline_factory=lambda limit, cats, force, rid: fake_pipe,
                vectorization_factory=lambda limit: fake_vec,
            )
            report = uc.execute_cycle(IngestionWorkerSettings(paper_limit=5, run_vectorization=True))
            self.assertEqual(report.status, "SUCCESS")
            self.assertTrue(fake_pipe.executed)
            self.assertTrue(fake_vec.executed)
            self.assertEqual(report.downloaded_count, 5)
            self.assertEqual(report.vectorized_count, 5)


if __name__ == "__main__":
    unittest.main()
