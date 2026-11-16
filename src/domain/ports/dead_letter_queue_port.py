"""Domain port interface for routing unrecoverable failures to Dead Letter Queue (DLQ)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.domain.entities.dead_letter_queue_record import DeadLetterQueueRecord


class DeadLetterQueuePort(ABC):
    """Abstract port for routing failed records to dead letter queue."""

    @abstractmethod
    def route_failure(
        self,
        native_id: str,
        stage: str,
        error_type: str,
        error_message: str,
        failed_payload: dict[str, Any],
        traceback_str: str = "",
        retry_count: int = 0,
        elapsed_seconds: float = 0.0,
        byte_size: int = 0,
        raw_pdf_burned: bool = False,
    ) -> DeadLetterQueueRecord:
        """Route unrecoverable failure to DLQ topic."""


class NullDeadLetterQueue(DeadLetterQueuePort):
    """Null-object implementation for offline runs."""

    def route_failure(
        self,
        native_id: str,
        stage: str,
        error_type: str,
        error_message: str,
        failed_payload: dict[str, Any],
        traceback_str: str = "",
        retry_count: int = 0,
        elapsed_seconds: float = 0.0,
        byte_size: int = 0,
        raw_pdf_burned: bool = False,
    ) -> DeadLetterQueueRecord:
        return DeadLetterQueueRecord(
            native_id=native_id,
            failure_stage=stage,
            error_type=error_type,
            error_message=error_message,
            payload=failed_payload,
            traceback=traceback_str,
            retry_count=retry_count,
            elapsed_seconds=elapsed_seconds,
            byte_size=byte_size,
            raw_pdf_burned=raw_pdf_burned,
        )
