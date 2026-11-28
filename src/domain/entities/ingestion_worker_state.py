"""Pure domain entities representing the Managed Data Ingestion Worker state and readiness."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PipelineStageProbeResult:
    """Live connectivity and health outcome for one mandatory pipeline stage."""

    stage_id: str  # "arxiv_api" | "kafka" | "minio" | "pgvector" | "specter2"
    target_host: str
    target_port: int | None
    status: str  # "UP" | "DOWN" | "SKIPPED"
    latency_ms: float | None = None
    error_code: str | None = None
    error_message: str | None = None
    checked_at_utc: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage_id": self.stage_id,
            "target_host": self.target_host,
            "target_port": self.target_port,
            "status": self.status,
            "latency_ms": self.latency_ms,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "checked_at_utc": self.checked_at_utc,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PipelineStageProbeResult:
        return cls(
            stage_id=str(data.get("stage_id", "")),
            target_host=str(data.get("target_host", "")),
            target_port=data.get("target_port"),
            status=str(data.get("status", "DOWN")),
            latency_ms=data.get("latency_ms"),
            error_code=data.get("error_code"),
            error_message=data.get("error_message"),
            checked_at_utc=str(data.get("checked_at_utc", "")),
        )


@dataclass(frozen=True)
class PipelineReadinessReport:
    """Consolidated fail-closed pre-flight readiness across all required pipeline stages."""

    is_ready: bool
    checked_at_utc: str
    stages: list[PipelineStageProbeResult] = field(default_factory=list)
    failed_stage_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_ready": self.is_ready,
            "checked_at_utc": self.checked_at_utc,
            "stages": [s.to_dict() for s in self.stages],
            "failed_stage_ids": list(self.failed_stage_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PipelineReadinessReport:
        stages = [
            PipelineStageProbeResult.from_dict(item)
            for item in data.get("stages", [])
            if isinstance(item, dict)
        ]
        failed = [str(s) for s in data.get("failed_stage_ids", [])]
        return cls(
            is_ready=bool(data.get("is_ready", False)),
            checked_at_utc=str(data.get("checked_at_utc", "")),
            stages=stages,
            failed_stage_ids=failed,
        )


@dataclass(frozen=True)
class IngestionWorkerSettings:
    """Persisted runtime configuration for the standalone Data Ingestion Worker."""

    loop_interval_seconds: int = 3600
    paper_limit: int = 25
    categories: list[str] = field(default_factory=lambda: ["cs.AI", "cs.LG", "cs.CL"])
    force_download: bool = False
    run_vectorization: bool = True
    updated_at_utc: str = ""
    config_source: str = "env"  # "env" | "runtime_override"

    def to_dict(self) -> dict[str, Any]:
        return {
            "loop_interval_seconds": self.loop_interval_seconds,
            "paper_limit": self.paper_limit,
            "categories": list(self.categories),
            "force_download": self.force_download,
            "run_vectorization": self.run_vectorization,
            "updated_at_utc": self.updated_at_utc,
            "config_source": self.config_source,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> IngestionWorkerSettings:
        raw_cats = data.get("categories")
        categories = (
            [str(c).strip() for c in raw_cats if str(c).strip()]
            if isinstance(raw_cats, list)
            else ["cs.AI", "cs.LG", "cs.CL"]
        )
        return cls(
            loop_interval_seconds=int(data.get("loop_interval_seconds", 3600)),
            paper_limit=min(50, max(1, int(data.get("paper_limit", 25)))),
            categories=categories or ["cs.AI", "cs.LG", "cs.CL"],
            force_download=bool(data.get("force_download", False)),
            run_vectorization=bool(data.get("run_vectorization", True)),
            updated_at_utc=str(data.get("updated_at_utc", "")),
            config_source=str(data.get("config_source", "runtime_override")),
        )


@dataclass(frozen=True)
class WorkerStationExecutionRecord:
    """Execution telemetry for a single station inside a worker cycle."""

    station_id: str
    status: str  # "OK" | "WARNING" | "FAIL" | "SKIPPED"
    duration_seconds: float | None = None
    items_processed: int | None = None
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "station_id": self.station_id,
            "status": self.status,
            "duration_seconds": self.duration_seconds,
            "items_processed": self.items_processed,
            "error_message": self.error_message,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkerStationExecutionRecord:
        return cls(
            station_id=str(data.get("station_id", "")),
            status=str(data.get("status", "UNKNOWN")),
            duration_seconds=data.get("duration_seconds"),
            items_processed=data.get("items_processed"),
            error_message=data.get("error_message"),
        )


@dataclass(frozen=True)
class IngestionWorkerCycleReport:
    """Outcome record of one managed ingestion worker cycle."""

    cycle_id: str
    trigger_source: str  # "scheduled" | "manual" | "startup"
    status: str  # "SUCCESS" | "FAILED" | "BLOCKED" | "RUNNING"
    started_at_utc: str
    finished_at_utc: str | None = None
    duration_seconds: float | None = None
    paper_limit_requested: int = 0
    categories: list[str] = field(default_factory=list)
    discovered_count: int = 0
    downloaded_count: int = 0
    structured_count: int = 0
    vectorized_count: int = 0
    error_message: str | None = None
    failed_stage_ids: list[str] = field(default_factory=list)
    stations: list[WorkerStationExecutionRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cycle_id": self.cycle_id,
            "trigger_source": self.trigger_source,
            "status": self.status,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "duration_seconds": self.duration_seconds,
            "paper_limit_requested": self.paper_limit_requested,
            "categories": list(self.categories),
            "discovered_count": self.discovered_count,
            "downloaded_count": self.downloaded_count,
            "structured_count": self.structured_count,
            "vectorized_count": self.vectorized_count,
            "error_message": self.error_message,
            "failed_stage_ids": list(self.failed_stage_ids),
            "stations": [s.to_dict() for s in self.stations],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> IngestionWorkerCycleReport:
        stations = [
            WorkerStationExecutionRecord.from_dict(item)
            for item in data.get("stations", [])
            if isinstance(item, dict)
        ]
        return cls(
            cycle_id=str(data.get("cycle_id", "")),
            trigger_source=str(data.get("trigger_source", "scheduled")),
            status=str(data.get("status", "FAILED")),
            started_at_utc=str(data.get("started_at_utc", "")),
            finished_at_utc=data.get("finished_at_utc"),
            duration_seconds=data.get("duration_seconds"),
            paper_limit_requested=int(data.get("paper_limit_requested", 0)),
            categories=[str(c) for c in data.get("categories", [])],
            discovered_count=int(data.get("discovered_count", 0)),
            downloaded_count=int(data.get("downloaded_count", 0)),
            structured_count=int(data.get("structured_count", 0)),
            vectorized_count=int(data.get("vectorized_count", 0)),
            error_message=data.get("error_message"),
            failed_stage_ids=[str(s) for s in data.get("failed_stage_ids", [])],
            stations=stations,
        )


@dataclass(frozen=True)
class IngestionWorkerRuntimeState:
    """Live operational heartbeat and lifecycle snapshot of the standalone worker process."""

    worker_online: bool = False
    pid: int | None = None
    lifecycle_status: str = "OFFLINE"  # "IDLE" | "RUNNING" | "PAUSED" | "BLOCKED" | "OFFLINE" | "ERROR"
    active_cycle_id: str | None = None
    started_at_utc: str | None = None
    heartbeat_at_utc: str | None = None
    last_run_at_utc: str | None = None
    next_scheduled_run_at_utc: str | None = None
    total_cycles_completed: int = 0
    consecutive_failures: int = 0
    blocked_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "worker_online": self.worker_online,
            "pid": self.pid,
            "lifecycle_status": self.lifecycle_status,
            "active_cycle_id": self.active_cycle_id,
            "started_at_utc": self.started_at_utc,
            "heartbeat_at_utc": self.heartbeat_at_utc,
            "last_run_at_utc": self.last_run_at_utc,
            "next_scheduled_run_at_utc": self.next_scheduled_run_at_utc,
            "total_cycles_completed": self.total_cycles_completed,
            "consecutive_failures": self.consecutive_failures,
            "blocked_reason": self.blocked_reason,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> IngestionWorkerRuntimeState:
        return cls(
            worker_online=bool(data.get("worker_online", False)),
            pid=data.get("pid"),
            lifecycle_status=str(data.get("lifecycle_status", "OFFLINE")),
            active_cycle_id=data.get("active_cycle_id"),
            started_at_utc=data.get("started_at_utc"),
            heartbeat_at_utc=data.get("heartbeat_at_utc"),
            last_run_at_utc=data.get("last_run_at_utc"),
            next_scheduled_run_at_utc=data.get("next_scheduled_run_at_utc"),
            total_cycles_completed=int(data.get("total_cycles_completed", 0)),
            consecutive_failures=int(data.get("consecutive_failures", 0)),
            blocked_reason=data.get("blocked_reason"),
        )


@dataclass(frozen=True)
class WorkerControlCommand:
    """IPC command submitted by FastAPI and consumed by the standalone worker."""

    command_id: str
    action: str  # "trigger" | "pause" | "resume" | "reset_from_env"
    created_at_utc: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "command_id": self.command_id,
            "action": self.action,
            "created_at_utc": self.created_at_utc,
            "payload": dict(self.payload),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkerControlCommand:
        return cls(
            command_id=str(data.get("command_id", "")),
            action=str(data.get("action", "")),
            created_at_utc=str(data.get("created_at_utc", "")),
            payload=dict(data.get("payload") or {}),
        )
