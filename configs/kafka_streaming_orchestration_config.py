"""Configuration dataclass for Kafka streaming orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class KafkaStreamingOrchestrationConfig:
    """Typed settings for Kafka brokers, topics, and consumer groups."""

    enabled: bool = False
    bootstrap_servers: str = "localhost:9092"
    arvix_urls_topic: str = "arvix-urls"
    pdf_ready_topic: str = "pdf-ready"
    json_extracted_topic: str = "json-extracted"
    dlq_topic: str = "arxiv-dlq"
    consumer_group_id: str = "arxiv-pipeline-consumer"
    auto_offset_reset: str = "earliest"
    max_retries: int = 3
    retry_backoff_seconds: float = 1.0
    timeout_seconds: float = 10.0

    @classmethod
    def from_env(cls) -> KafkaStreamingOrchestrationConfig:
        """Create configuration reading optional environment variable overrides."""
        return cls(
            enabled=os.getenv("KAFKA_ENABLED", "false").lower() in ("true", "1", "yes"),
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
            arvix_urls_topic=os.getenv("KAFKA_TOPIC_ARVIX_URLS", "arvix-urls"),
            pdf_ready_topic=os.getenv("KAFKA_TOPIC_PDF_READY", "pdf-ready"),
            json_extracted_topic=os.getenv("KAFKA_TOPIC_JSON_EXTRACTED", "json-extracted"),
            dlq_topic=os.getenv("KAFKA_TOPIC_DLQ", "arxiv-dlq"),
            consumer_group_id=os.getenv("KAFKA_GROUP_ID", "arxiv-pipeline-consumer"),
            auto_offset_reset=os.getenv("KAFKA_AUTO_OFFSET_RESET", "earliest"),
            max_retries=int(os.getenv("KAFKA_MAX_RETRIES", "3")),
            retry_backoff_seconds=float(os.getenv("KAFKA_RETRY_BACKOFF", "1.0")),
            timeout_seconds=float(os.getenv("KAFKA_TIMEOUT", "10.0")),
        )
