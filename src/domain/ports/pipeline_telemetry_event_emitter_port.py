"""Domain port interface for pipeline telemetry event emission."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class EventEmitterPort(Protocol):
    """Port for emitting structured pipeline progress telemetry events."""

    def emit(self, event_type: str, **data: Any) -> None:
        """Emit an event payload."""
        ...

    def close(self) -> None:
        """Flush and release any underlying event writer resources."""
        ...


class NullEventEmitter:
    """No-op event emitter for headless or test execution."""

    def emit(self, event_type: str, **data: Any) -> None:
        return None

    def close(self) -> None:
        return None
