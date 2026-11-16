"""Domain port interface for streaming message consumers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class StreamingEventConsumerPort(ABC):
    """Abstract port for polling and subscribing to topic partitions."""

    @abstractmethod
    def subscribe(self, topics: list[str]) -> None:
        """Subscribe to designated topics."""

    @abstractmethod
    def poll_events(
        self,
        timeout_ms: int = 1000,
        max_records: int = 10,
    ) -> list[dict[str, Any]]:
        """Poll events from subscribed topics."""

    @abstractmethod
    def commit(self) -> None:
        """Commit consumer offsets."""

    @abstractmethod
    def close(self) -> None:
        """Close consumer connection."""
