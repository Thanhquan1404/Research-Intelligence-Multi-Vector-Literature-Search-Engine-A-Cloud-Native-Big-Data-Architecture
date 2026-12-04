"""Application use case: Executes one fail-closed, pre-flight gated data ingestion cycle."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from src.application.use_cases.run_arxiv_pipeline_use_case import (
    RunArxivPipelineUseCase,
)
from src.application.use_cases.vectorize_arxiv_parquet_use_case import (
    VectorizeArxivParquetUseCase,
)
from src.domain.entities.ingestion_worker_state import (
    IngestionWorkerCycleReport,
    IngestionWorkerSettings,
    WorkerStationExecutionRecord,
)
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RunManagedIngestionWorkerUseCase:
    """Executes one guarded pipeline cycle: Pre-Flight Gate -> Stations 1-4 -> Optional Station 5."""

    def __init__(
        self,
        readiness_prober: PipelineStageReadinessProberPort,
        state_repository: IngestionWorkerStateRepositoryPort,
        pipeline_factory: Callable[[int, list[str], bool, str], RunArxivPipelineUseCase],
        vectorization_factory: Callable[[int], VectorizeArxivParquetUseCase] | None = None,
    ) -> None:
        self._prober = readiness_prober
        self._repo = state_repository
        self._pipeline_factory = pipeline_factory
        self._vectorization_factory = vectorization_factory

    def execute_cycle(
        self,
        settings: IngestionWorkerSettings,
        *,
        trigger_source: str = "scheduled",
        override_paper_limit: int | None = None,
        override_categories: list[str] | None = None,
    ) -> IngestionWorkerCycleReport:
        """Run a single pre-flight gated ingestion & optional vectorization cycle."""
        cycle_id = f"cyc-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
        started_at = _utc_now_iso()
        t0 = time.perf_counter()

        effective_limit = override_paper_limit or settings.paper_limit
        effective_categories = list(override_categories or settings.categories)

        # 1. Fail-Closed Pre-Flight Dependency Gate
        readiness = self._prober.probe_all_stages()
        if not readiness.is_ready:
            failed_details = [
                f"{s.stage_id} ({s.error_code or 'DOWN'})"
                for s in readiness.stages
                if s.status == "DOWN"
            ]
            error_msg = (
                "Pre-flight pipeline readiness check failed; cycle blocked. "
                f"Unavailable stages: {', '.join(failed_details) or ', '.join(readiness.failed_stage_ids)}"
            )
            logger.error("[%s] %s", cycle_id, error_msg)
            report = IngestionWorkerCycleReport(
                cycle_id=cycle_id,
                trigger_source=trigger_source,
                status="BLOCKED",
                started_at_utc=started_at,
                finished_at_utc=_utc_now_iso(),
                duration_seconds=round(time.perf_counter() - t0, 3),
                paper_limit_requested=effective_limit,
                categories=effective_categories,
                error_message=error_msg,
                failed_stage_ids=list(readiness.failed_stage_ids),
                stations=[
                    WorkerStationExecutionRecord(
                        station_id="preflight_readiness_gate",
                        status="FAIL",
                        duration_seconds=round(time.perf_counter() - t0, 3),
                        error_message=error_msg,
                    )
                ],
            )
            self._repo.append_cycle_report(report)
            return report

        stations_log: list[WorkerStationExecutionRecord] = [
            WorkerStationExecutionRecord(
                station_id="preflight_readiness_gate",
                status="OK",
                duration_seconds=round(time.perf_counter() - t0, 3),
                items_processed=len(readiness.stages),
            )
        ]

        discovered_count = 0
        downloaded_count = 0
        structured_count = 0
        vectorized_count = 0

        try:
            # 2. Execute Stations 1-4 (Health -> Discover/Download/Kafka/MinIO -> Structuring/Parquet -> Audit)
            pipeline_uc = self._pipeline_factory(
                effective_limit,
                effective_categories,
                settings.force_download,
                cycle_id,
            )
            t_pipe = time.perf_counter()
            outcome: dict[str, Any] = pipeline_uc.execute()
            pipe_duration = round(time.perf_counter() - t_pipe, 3)

            for st_res in outcome.get("station_results", []):
                details = st_res.details if isinstance(st_res.details, dict) else {}
                items: int | None = None
                if st_res.station_name == "ingest":
                    discovered_count = int(details.get("discovered_count", 0))
                    downloaded_count = int(details.get("downloaded_count", 0))
                    items = downloaded_count
                elif st_res.station_name == "structuring":
                    summary = details.get("summary", {})
                    structured_count = int(
                        summary.get("total", summary.get("total_processed", summary.get("valid", 0)))
                    )
                    items = structured_count

                stations_log.append(
                    WorkerStationExecutionRecord(
                        station_id=st_res.station_name,
                        status=st_res.status,
                        duration_seconds=None,
                        items_processed=items,
                        error_message=st_res.error,
                    )
                )

            if outcome.get("status") == "FAIL":
                err = str(outcome.get("error") or "Core ingestion pipeline failed")
                report = IngestionWorkerCycleReport(
                    cycle_id=cycle_id,
                    trigger_source=trigger_source,
                    status="FAILED",
                    started_at_utc=started_at,
                    finished_at_utc=_utc_now_iso(),
                    duration_seconds=round(time.perf_counter() - t0, 3),
                    paper_limit_requested=effective_limit,
                    categories=effective_categories,
                    discovered_count=discovered_count,
                    downloaded_count=downloaded_count,
                    structured_count=structured_count,
                    vectorized_count=0,
                    error_message=err,
                    stations=stations_log,
                )
                self._repo.append_cycle_report(report)
                return report

            # 3. Optional Station 5: SPECTER2 GPU Vectorization -> pgvector (process all pending papers)
            if settings.run_vectorization and self._vectorization_factory is not None:
                t_vec = time.perf_counter()
                vec_uc = self._vectorization_factory(0)
                vec_summary = vec_uc.execute()
                vec_duration = round(time.perf_counter() - t_vec, 3)
                vec_status = str(vec_summary.get("status", "FAIL"))
                vec_details = vec_summary.get("details") or {}
                vectorized_count = int(vec_details.get("papers_vectorized", 0))
                vec_err = vec_summary.get("error")

                stations_log.append(
                    WorkerStationExecutionRecord(
                        station_id="specter2_vectorization",
                        status=vec_status,
                        duration_seconds=vec_duration,
                        items_processed=vectorized_count,
                        error_message=str(vec_err) if vec_err else None,
                    )
                )

                if vec_status == "FAIL":
                    err = str(vec_err or "SPECTER2 vectorization station failed")
                    report = IngestionWorkerCycleReport(
                        cycle_id=cycle_id,
                        trigger_source=trigger_source,
                        status="FAILED",
                        started_at_utc=started_at,
                        finished_at_utc=_utc_now_iso(),
                        duration_seconds=round(time.perf_counter() - t0, 3),
                        paper_limit_requested=effective_limit,
                        categories=effective_categories,
                        discovered_count=discovered_count,
                        downloaded_count=downloaded_count,
                        structured_count=structured_count,
                        vectorized_count=vectorized_count,
                        error_message=err,
                        stations=stations_log,
                    )
                    self._repo.append_cycle_report(report)
                    return report
            else:
                stations_log.append(
                    WorkerStationExecutionRecord(
                        station_id="specter2_vectorization",
                        status="SKIPPED",
                        duration_seconds=0.0,
                        items_processed=0,
                    )
                )

            logger.info(
                "[%s] Cycle completed successfully in %.2fs (pipe=%.2fs, discovered=%d, downloaded=%d, structured=%d, vectorized=%d)",
                cycle_id,
                time.perf_counter() - t0,
                pipe_duration,
                discovered_count,
                downloaded_count,
                structured_count,
                vectorized_count,
            )

            cycle_status = "SUCCESS"
            zero_discovery_msg: str | None = None
            if trigger_source == "manual" and discovered_count == 0:
                cycle_status = "WARNING"
                zero_discovery_msg = (
                    "No new unseen papers discovered across configured categories within scan window."
                )
                logger.warning("[%s] %s", cycle_id, zero_discovery_msg)

            report = IngestionWorkerCycleReport(
                cycle_id=cycle_id,
                trigger_source=trigger_source,
                status=cycle_status,
                started_at_utc=started_at,
                finished_at_utc=_utc_now_iso(),
                duration_seconds=round(time.perf_counter() - t0, 3),
                paper_limit_requested=effective_limit,
                categories=effective_categories,
                discovered_count=discovered_count,
                downloaded_count=downloaded_count,
                structured_count=structured_count,
                vectorized_count=vectorized_count,
                error_message=zero_discovery_msg,
                stations=stations_log,
            )
            self._repo.append_cycle_report(report)
            return report

        except Exception as exc:
            logger.exception("[%s] Unhandled exception during ingestion cycle: %s", cycle_id, exc)
            report = IngestionWorkerCycleReport(
                cycle_id=cycle_id,
                trigger_source=trigger_source,
                status="FAILED",
                started_at_utc=started_at,
                finished_at_utc=_utc_now_iso(),
                duration_seconds=round(time.perf_counter() - t0, 3),
                paper_limit_requested=effective_limit,
                categories=effective_categories,
                discovered_count=discovered_count,
                downloaded_count=downloaded_count,
                structured_count=structured_count,
                vectorized_count=vectorized_count,
                error_message=f"{type(exc).__name__}: {exc}",
                stations=stations_log,
            )
            self._repo.append_cycle_report(report)
            return report
