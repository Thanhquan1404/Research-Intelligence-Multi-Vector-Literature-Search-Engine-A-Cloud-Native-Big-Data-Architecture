"""Secondary Use Case: Launches and drives the Rich terminal telemetry dashboard."""

from __future__ import annotations

from typing import Protocol


class DashboardRendererProtocol(Protocol):
    """Protocol for dashboard renderers."""

    def run(self) -> int:
        """Run the dashboard loop and return exit code."""
        ...


class RunRichTerminalDashboardUseCase:
    """Application use case for monitoring live pipeline events in the terminal."""

    def __init__(self, renderer: DashboardRendererProtocol) -> None:
        self._renderer = renderer

    def execute(self) -> int:
        """Execute the dashboard live view."""
        return self._renderer.run()
