"""Domain port interface for persisting worker settings, runtime state, commands, and history."""

from __future__ import annotations

from typing import Protocol

from src.domain.entities.ingestion_worker_state import (
    IngestionWorkerCycleReport,
    IngestionWorkerRuntimeState,
    IngestionWorkerSettings,
    WorkerControlCommand,
)


class IngestionWorkerStateRepositoryPort(Protocol):
    """Port coordinating atomic IPC persistence between scripts/run_worker.py and FastAPI."""

    def load_settings(self, defaults: IngestionWorkerSettings) -> IngestionWorkerSettings:
        """Load persisted settings, seeding from defaults if none exist on disk."""
        ...

    def save_settings(self, settings: IngestionWorkerSettings) -> IngestionWorkerSettings:
        """Atomically persist runtime worker settings."""
        ...

    def reset_settings_to_defaults(
        self, defaults: IngestionWorkerSettings
    ) -> IngestionWorkerSettings:
        """Overwrite persisted settings with .env initial defaults."""
        ...

    def load_runtime_state(self) -> IngestionWorkerRuntimeState:
        """Load live worker runtime state, verifying PID and heartbeat freshness."""
        ...

    def save_runtime_state(self, state: IngestionWorkerRuntimeState) -> None:
        """Atomically persist worker heartbeat and lifecycle state."""
        ...

    def enqueue_command(self, command: WorkerControlCommand) -> None:
        """Atomically enqueue a control command for the standalone worker process."""
        ...

    def pop_pending_commands(self) -> list[WorkerControlCommand]:
        """Atomically read and clear pending IPC commands."""
        ...

    def append_cycle_report(self, report: IngestionWorkerCycleReport) -> None:
        """Append a finished or blocked cycle report to bounded history."""
        ...

    def list_recent_cycles(self, limit: int = 20) -> list[IngestionWorkerCycleReport]:
        """Return most recent cycle reports ordered newest-first (empty list when none)."""
        ...
