"""Rich terminal UI live telemetry dashboard configuration."""

from __future__ import annotations

from pydantic import BaseModel


class RichTerminalDashboardConfig(BaseModel):
    """Configuration for the Rich terminal live monitor."""

    refresh_hz: float = 4.0
    from_start: bool = False
