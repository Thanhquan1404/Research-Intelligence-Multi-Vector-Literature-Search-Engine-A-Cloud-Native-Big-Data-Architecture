"""Domain entity representing a message transmitted across Kafka topics."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class StreamingPipelineEvent:
    """Pure domain event carrying payload and tracing metadata."""

    topic: str
    key: str
    event_type: str
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: f"evt-{uuid.uuid4().hex[:12]}")
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert domain event into serializable dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "topic": self.topic,
            "key": self.key,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }
