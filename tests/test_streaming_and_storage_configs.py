"""Unit tests for Kafka streaming and MinIO storage configuration dataclasses."""

from __future__ import annotations

import os
import unittest

from configs.kafka_streaming_orchestration_config import (
    KafkaStreamingOrchestrationConfig,
)
from configs.minio_storage_service_config import MinioStorageServiceConfig


class TestStreamingAndStorageConfigs(unittest.TestCase):
    """Test configuration instantiation, defaults, and environment overrides."""

    def test_kafka_config_defaults(self) -> None:
        cfg = KafkaStreamingOrchestrationConfig()
        self.assertFalse(cfg.enabled)
        self.assertEqual(cfg.bootstrap_servers, "localhost:9092")
        self.assertEqual(cfg.arvix_urls_topic, "arvix-urls")
        self.assertEqual(cfg.pdf_ready_topic, "pdf-ready")
        self.assertEqual(cfg.json_extracted_topic, "json-extracted")
        self.assertEqual(cfg.dlq_topic, "arxiv-dlq")

    def test_kafka_config_from_env(self) -> None:
        os.environ["KAFKA_ENABLED"] = "true"
        os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "custom-kafka:9092"
        os.environ["KAFKA_MAX_RETRIES"] = "5"
        try:
            cfg = KafkaStreamingOrchestrationConfig.from_env()
            self.assertTrue(cfg.enabled)
            self.assertEqual(cfg.bootstrap_servers, "custom-kafka:9092")
            self.assertEqual(cfg.max_retries, 5)
        finally:
            os.environ.pop("KAFKA_ENABLED", None)
            os.environ.pop("KAFKA_BOOTSTRAP_SERVERS", None)
            os.environ.pop("KAFKA_MAX_RETRIES", None)

    def test_minio_config_defaults(self) -> None:
        cfg = MinioStorageServiceConfig()
        self.assertFalse(cfg.enabled)
        self.assertEqual(cfg.endpoint_url, "localhost:9000")
        self.assertEqual(cfg.raw_staging_bucket, "raw-arxiv-pdfs")
        self.assertEqual(cfg.parquet_lake_bucket, "arxiv-parquet-lake")

    def test_minio_config_from_env(self) -> None:
        os.environ["MINIO_ENABLED"] = "true"
        os.environ["MINIO_ENDPOINT"] = "s3.internal:9000"
        try:
            cfg = MinioStorageServiceConfig.from_env()
            self.assertTrue(cfg.enabled)
            self.assertEqual(cfg.endpoint_url, "s3.internal:9000")
        finally:
            os.environ.pop("MINIO_ENABLED", None)
            os.environ.pop("MINIO_ENDPOINT", None)


if __name__ == "__main__":
    unittest.main()
