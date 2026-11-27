"""Handler for reading and updating Airflow execution settings."""

from __future__ import annotations

from src.application.DTO.airflow.AirflowSettingsDTO import (
    AirflowSettingsRequestDTO,
    AirflowSettingsResponseDTO,
)
from src.domain.entities.airflow_orchestration_entity import AirflowExecutionSettings
from src.domain.ports.airflow_orchestration_port import AirflowOrchestrationPort


class AirflowSettingsHandler:
    """Manages pipeline loop interval and batch size settings."""

    def __init__(self, airflow_port: AirflowOrchestrationPort) -> None:
        self._port = airflow_port

    def get_settings(self) -> AirflowSettingsResponseDTO:
        """Fetch current persisted settings."""
        settings = self._port.get_execution_settings()
        return AirflowSettingsResponseDTO(
            schedule_interval=settings.schedule_interval,
            batch_size=settings.batch_size,
            next_run_display=settings.next_run_display,
        )

    def update_settings(
        self, request: AirflowSettingsRequestDTO
    ) -> AirflowSettingsResponseDTO:
        """Update and persist new settings."""
        display = f"Every {request.schedule_interval} (Batch: {request.batch_size})"
        updated = self._port.update_execution_settings(
            AirflowExecutionSettings(
                schedule_interval=request.schedule_interval,
                batch_size=request.batch_size,
                next_run_display=display,
            )
        )
        return AirflowSettingsResponseDTO(
            schedule_interval=updated.schedule_interval,
            batch_size=updated.batch_size,
            next_run_display=updated.next_run_display,
        )
