"""Concrete external adapters for HTTP APIs, PDF extraction, events, and rendering."""

from __future__ import annotations

from src.infrastructure.adapters.arxiv_atom_api_http_client import ArxivApiClient
from src.infrastructure.adapters.arxiv_pdf_binary_downloader import ArxivPdfFetcher
from src.infrastructure.adapters.daily_rotating_jsonl_event_emitter import (
    JsonlEventEmitter,
)
from src.infrastructure.adapters.kafka_dead_letter_queue_adapter import (
    KafkaDeadLetterQueueAdapter,
)
from src.infrastructure.adapters.kafka_topic_event_producer import (
    KafkaTopicEventProducer,
)
from src.infrastructure.adapters.minio_s3_parquet_data_lake_adapter import (
    MinioS3ParquetDataLakeAdapter,
)
from src.infrastructure.adapters.minio_s3_transient_blob_storage_adapter import (
    MinioS3TransientBlobStorageAdapter,
)
from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)
from src.infrastructure.adapters.pypdf_arxiv_document_extractor import PypdfExtractor
from src.infrastructure.adapters.rich_terminal_telemetry_dashboard import (
    RichTerminalDashboard,
)

__all__ = [
    "ArxivApiClient",
    "ArxivPdfFetcher",
    "JsonlEventEmitter",
    "KafkaDeadLetterQueueAdapter",
    "KafkaTopicEventProducer",
    "MinioS3ParquetDataLakeAdapter",
    "MinioS3TransientBlobStorageAdapter",
    "PyArrowHierarchicalParquetSerializer",
    "PypdfExtractor",
    "RichTerminalDashboard",
]
