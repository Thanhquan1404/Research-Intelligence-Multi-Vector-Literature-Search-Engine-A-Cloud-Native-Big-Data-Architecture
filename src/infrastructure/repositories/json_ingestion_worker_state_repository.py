"""Infrastructure repository: Atomic JSON IPC persistence for the standalone ingestion worker."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.entities.ingestion_worker_state import (
    IngestionWorkerCycleReport,
    IngestionWorkerRuntimeState,
    IngestionWorkerSettings,
    WorkerControlCommand,
)
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _is_pid_alive(pid: int | None) -> bool:
    if pid is None or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class JsonIngestionWorkerStateRepository(IngestionWorkerStateRepositoryPort):
    """Thread-safe atomic JSON repository coordinating scripts/run_worker.py and FastAPI."""

    def __init__(
        self,
        state_dir: str | Path = "data/worker",
        *,
        heartbeat_stale_threshold_seconds: float = 15.0,
        max_history_entries: int = 50,
    ) -> None:
        self._dir = Path(state_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._settings_path = self._dir / "worker_settings.json"
        self._runtime_path = self._dir / "worker_runtime_state.json"
        self._commands_path = self._dir / "worker_command_queue.json"
        self._history_path = self._dir / "worker_run_history.json"
        self._stale_threshold = heartbeat_stale_threshold_seconds
        self._max_history = max(5, max_history_entries)
        self._lock = threading.Lock()

    def _atomic_write_json(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(path.suffix + f".tmp.{os.getpid()}.{threading.get_ident()}")
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp_path, path)

    def _read_json(self, path: Path) -> Any | None:
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def load_settings(self, defaults: IngestionWorkerSettings) -> IngestionWorkerSettings:
        """Load persisted settings; seed worker_settings.json from defaults if missing."""
        with self._lock:
            raw = self._read_json(self._settings_path)
            if isinstance(raw, dict):
                return IngestionWorkerSettings.from_dict(raw)
            seeded = IngestionWorkerSettings(
                loop_interval_seconds=defaults.loop_interval_seconds,
                paper_limit=defaults.paper_limit,
                categories=list(defaults.categories),
                force_download=defaults.force_download,
                run_vectorization=defaults.run_vectorization,
                updated_at_utc=defaults.updated_at_utc or _utc_now().isoformat(),
                config_source="env",
            )
            self._atomic_write_json(self._settings_path, seeded.to_dict())
            return seeded

    def save_settings(self, settings: IngestionWorkerSettings) -> IngestionWorkerSettings:
        with self._lock:
            updated = IngestionWorkerSettings(
                loop_interval_seconds=settings.loop_interval_seconds,
                paper_limit=settings.paper_limit,
                categories=list(settings.categories),
                force_download=settings.force_download,
                run_vectorization=settings.run_vectorization,
                updated_at_utc=_utc_now().isoformat(),
                config_source=settings.config_source or "runtime_override",
            )
            self._atomic_write_json(self._settings_path, updated.to_dict())
            return updated

    def reset_settings_to_defaults(
        self, defaults: IngestionWorkerSettings
    ) -> IngestionWorkerSettings:
        with self._lock:
            reset = IngestionWorkerSettings(
                loop_interval_seconds=defaults.loop_interval_seconds,
                paper_limit=defaults.paper_limit,
                categories=list(defaults.categories),
                force_download=defaults.force_download,
                run_vectorization=defaults.run_vectorization,
                updated_at_utc=_utc_now().isoformat(),
                config_source="env",
            )
            self._atomic_write_json(self._settings_path, reset.to_dict())
            return reset

    def load_runtime_state(self) -> IngestionWorkerRuntimeState:
        """Load worker runtime state and enforce real PID + heartbeat liveness."""
        with self._lock:
            raw = self._read_json(self._runtime_path)
            if not isinstance(raw, dict):
                return IngestionWorkerRuntimeState(
                    worker_online=False,
                    pid=None,
                    lifecycle_status="OFFLINE",
                )
            state = IngestionWorkerRuntimeState.from_dict(raw)

            pid_alive = _is_pid_alive(state.pid)
            heartbeat_fresh = False
            if state.heartbeat_at_utc:
                try:
                    hb_dt = datetime.fromisoformat(state.heartbeat_at_utc)
                    if hb_dt.tzinfo is None:
                        hb_dt = hb_dt.replace(tzinfo=timezone.utc)
                    age = (_utc_now() - hb_dt).total_seconds()
                    heartbeat_fresh = age <= self._stale_threshold
                except ValueError:
                    heartbeat_fresh = False

            if not (state.worker_online and pid_alive and heartbeat_fresh):
                return IngestionWorkerRuntimeState(
                    worker_online=False,
                    pid=None,
                    lifecycle_status="OFFLINE",
                    active_cycle_id=None,
                    started_at_utc=state.started_at_utc,
                    heartbeat_at_utc=state.heartbeat_at_utc,
                    last_run_at_utc=state.last_run_at_utc,
                    next_scheduled_run_at_utc=None,
                    total_cycles_completed=state.total_cycles_completed,
                    consecutive_failures=state.consecutive_failures,
                    blocked_reason="Worker process is not running (run `python scripts/run_worker.py`).",
                )
            return state

    def save_runtime_state(self, state: IngestionWorkerRuntimeState) -> None:
        with self._lock:
            self._atomic_write_json(self._runtime_path, state.to_dict())

    def enqueue_command(self, command: WorkerControlCommand) -> None:
        with self._lock:
            existing = self._read_json(self._commands_path)
            queue = existing if isinstance(existing, list) else []
            queue.append(command.to_dict())
            self._atomic_write_json(self._commands_path, queue)

    def pop_pending_commands(self) -> list[WorkerControlCommand]:
        with self._lock:
            existing = self._read_json(self._commands_path)
            if not isinstance(existing, list) or not existing:
                return []
            self._atomic_write_json(self._commands_path, [])
            return [
                WorkerControlCommand.from_dict(item)
                for item in existing
                if isinstance(item, dict)
            ]

    def append_cycle_report(self, report: IngestionWorkerCycleReport) -> None:
        with self._lock:
            existing = self._read_json(self._history_path)
            history = existing if isinstance(existing, list) else []
            history.insert(0, report.to_dict())
            trimmed = history[: self._max_history]
            self._atomic_write_json(self._history_path, trimmed)

    def list_recent_cycles(self, limit: int = 20) -> list[IngestionWorkerCycleReport]:
        with self._lock:
            existing = self._read_json(self._history_path)
            if not isinstance(existing, list):
                return []
            return [
                IngestionWorkerCycleReport.from_dict(item)
                for item in existing[: max(1, limit)]
                if isinstance(item, dict)
            ]
