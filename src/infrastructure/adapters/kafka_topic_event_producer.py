"""Infrastructure adapter: publishes domain events to Kafka topics using kafka-python-ng."""

from __future__ import annotations

import json
from typing import Any

from kafka import KafkaProducer

from src.domain.entities.streaming_pipeline_event import StreamingPipelineEvent
from src.domain.ports.streaming_event_producer_port import StreamingEventProducerPort


class KafkaTopicEventProducer(StreamingEventProducerPort):
    """High-performance Kafka producer publishing domain events with retries."""

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        client_id: str = "arxiv-pipeline-producer",
        retries: int = 3,
        request_timeout_ms: int = 10000,
    ) -> None:
        self._bootstrap_servers = bootstrap_servers
        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            retries=retries,
            request_timeout_ms=request_timeout_ms,
            key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
            value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
        )

    def publish(
        self,
        topic: str,
        key: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Publish a domain event to the designated Kafka topic."""
        event = StreamingPipelineEvent(
            topic=topic,
            key=key,
            event_type=event_type,
            payload=payload,
        )
        self._producer.send(topic, key=key, value=event.to_dict())

    def flush(self) -> None:
        """Flush buffered messages to broker."""
        self._producer.flush()

    def close(self) -> None:
        """Close producer connection."""
        self._producer.close()
