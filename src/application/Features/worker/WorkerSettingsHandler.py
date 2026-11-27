"""Handler for reading, updating, and resetting ingestion worker settings."""

from __future__ import annotations

from src.application.DTO.worker.WorkerSettingsRequestDTO import (
    WorkerSettingsRequestDTO,
)
from src.application.DTO.worker.WorkerSettingsResponseDTO import (
    WorkerSettingsResponseDTO,
)
from src.application.Features.worker.WorkerSettingsValidator import (
    WorkerSettingsValidator,
)
from src.domain.entities.ingestion_worker_state import IngestionWorkerSettings
from src.domain.ports.ingestion_worker_state_repository_port import (
    IngestionWorkerStateRepositoryPort,
)


class WorkerSettingsValidationError(ValueError):
    """Raised when incoming worker settings fail domain validation rules."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


class WorkerSettingsHandler:
    """Manages persisted runtime settings in data/worker/worker_settings.json."""

    def __init__(
        self,
        state_repository: IngestionWorkerStateRepositoryPort,
        env_defaults: IngestionWorkerSettings,
        validator: WorkerSettingsValidator | None = None,
    ) -> None:
        self._repo = state_repository
        self._env_defaults = env_defaults
        self._validator = validator or WorkerSettingsValidator()

    @staticmethod
    def _to_dto(settings: IngestionWorkerSettings) -> WorkerSettingsResponseDTO:
        return WorkerSettingsResponseDTO(
            loop_interval_seconds=settings.loop_interval_seconds,
            paper_limit=settings.paper_limit,
            categories=list(settings.categories),
            force_download=settings.force_download,
            run_vectorization=settings.run_vectorization,
            updated_at_utc=settings.updated_at_utc,
            config_source=settings.config_source,
        )

    def get_settings(self) -> WorkerSettingsResponseDTO:
        """Load persisted settings (seeding from .env defaults on first read)."""
        current = self._repo.load_settings(self._env_defaults)
        return self._to_dto(current)

    def update_settings(
        self, request: WorkerSettingsRequestDTO
    ) -> WorkerSettingsResponseDTO:
        """Validate and atomically persist updated worker settings."""
        errors = self._validator.validate(request)
        if errors:
            raise WorkerSettingsValidationError(errors)

        current = self._repo.load_settings(self._env_defaults)
        categories = (
            [c.strip() for c in request.categories if c.strip()]
            if request.categories is not None
            else list(current.categories)
        )
        updated = self._repo.save_settings(
            IngestionWorkerSettings(
                loop_interval_seconds=request.loop_interval_seconds,
                paper_limit=request.paper_limit,
                categories=categories,
                force_download=(
                    request.force_download
                    if request.force_download is not None
                    else current.force_download
                ),
                run_vectorization=(
                    request.run_vectorization
                    if request.run_vectorization is not None
                    else current.run_vectorization
                ),
                config_source="runtime_override",
            )
        )
        return self._to_dto(updated)

    def reset_to_env_defaults(self) -> WorkerSettingsResponseDTO:
        """Reset worker_settings.json back to initial .env configuration."""
        reset = self._repo.reset_settings_to_defaults(self._env_defaults)
        return self._to_dto(reset)
