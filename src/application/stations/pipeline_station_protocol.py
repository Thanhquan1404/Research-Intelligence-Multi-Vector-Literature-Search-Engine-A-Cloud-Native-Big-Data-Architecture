"""Base protocol and execution outcome model for pipeline stations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class StationResult:
    """Standardized outcome of executing a pipeline station."""

    station_name: str
    status: str  # "OK", "FAIL", "SKIPPED", "WARNING"
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


@runtime_checkable
class PipelineStationProtocol(Protocol):
    """Protocol implemented by every station in the arXiv pipeline."""

    @property
    def station_name(self) -> str:
        """Name of the pipeline station."""
        ...

    def execute(self) -> StationResult:
        """Execute the station work and return a StationResult."""
        ...
