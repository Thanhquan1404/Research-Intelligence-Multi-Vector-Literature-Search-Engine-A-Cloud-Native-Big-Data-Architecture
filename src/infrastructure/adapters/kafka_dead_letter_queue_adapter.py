"""Infrastructure adapter: routes unrecoverable errors to Kafka Dead Letter Queue."""

from __future__ import annotations

from typing import Any

from src.domain.entities.dead_letter_queue_record import DeadLetterQueueRecord
from src.domain.ports.dead_letter_queue_port import DeadLetterQueuePort
from src.domain.ports.streaming_event_producer_port import StreamingEventProducerPort


class KafkaDeadLetterQueueAdapter(DeadLetterQueuePort):
    """Adapter publishing standardized failure envelopes to topic arxiv-dlq."""

    def __init__(
        self,
        producer: StreamingEventProducerPort,
        dlq_topic: str = "arxiv-dlq",
    ) -> None:
        self._producer = producer
        self._dlq_topic = dlq_topic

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
        """Publish failure record to DLQ topic."""
        record = DeadLetterQueueRecord(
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
        self._producer.publish(
            topic=self._dlq_topic,
            key=native_id,
            event_type="paper.pipeline_failure",
            payload=record.to_dict(),
        )
        self._producer.flush()
        return record
