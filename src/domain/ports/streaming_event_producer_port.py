"""Domain port interface for streaming message publishers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class StreamingEventProducerPort(ABC):
    """Abstract port for publishing messages to topic partitions."""

    @abstractmethod
    def publish(
        self,
        topic: str,
        key: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Publish an event with partition key to the target topic."""

    @abstractmethod
    def flush(self) -> None:
        """Ensure all buffered messages are delivered."""

    @abstractmethod
    def close(self) -> None:
        """Release underlying connections."""


class NullStreamingEventProducer(StreamingEventProducerPort):
    """Null-object implementation for local offline testing."""

    def publish(
        self,
        topic: str,
        key: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        pass

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass
