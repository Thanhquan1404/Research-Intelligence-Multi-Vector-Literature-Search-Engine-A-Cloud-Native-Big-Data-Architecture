"""Domain entity encapsulating Dead Letter Queue (DLQ) failure envelopes."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class DeadLetterQueueRecord:
    """Pure domain entity recording unrecoverable paper processing failures."""

    native_id: str
    failure_stage: str
    error_type: str
    error_message: str
    payload: dict[str, Any]
    traceback: str = ""
    retry_count: int = 0
    elapsed_seconds: float = 0.0
    byte_size: int = 0
    raw_pdf_burned: bool = False
    dlq_id: str = field(default_factory=lambda: f"dlq-{uuid.uuid4().hex[:12]}")
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert failure record into serializable dictionary."""
        return {
            "dlq_id": self.dlq_id,
            "native_id": self.native_id,
            "failure_stage": self.failure_stage,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "traceback": self.traceback,
            "retry_count": self.retry_count,
            "elapsed_seconds": self.elapsed_seconds,
            "byte_size": self.byte_size,
            "raw_pdf_burned": self.raw_pdf_burned,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }
