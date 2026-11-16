"""Domain port protocols for external system communication."""

from __future__ import annotations

from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.arxiv_pdf_downloader_port import PdfDownloaderPort
from src.domain.ports.arxiv_pdf_extractor_port import PdfExtractorPort
from src.domain.ports.dead_letter_queue_port import (
    DeadLetterQueuePort,
    NullDeadLetterQueue,
)
from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)
from src.domain.ports.parquet_data_lake_storage_port import (
    NullParquetDataLakeStorage,
    ParquetDataLakeStoragePort,
)
from src.domain.ports.paper_lake_reader_port import (
    NullPaperLakeReader,
    PaperLakeReaderPort,
)
from src.domain.ports.paper_vector_repository_port import (
    NullPaperVectorRepository,
    PaperVectorRepositoryPort,
)
from src.domain.ports.pipeline_telemetry_event_emitter_port import (
    EventEmitterPort,
    NullEventEmitter,
)
from src.domain.ports.specter_model_embedding_port import (
    NullSpecterModelEmbedding,
    SpecterModelEmbeddingPort,
)
from src.domain.ports.streaming_event_consumer_port import StreamingEventConsumerPort
from src.domain.ports.streaming_event_producer_port import (
    NullStreamingEventProducer,
    StreamingEventProducerPort,
)
from src.domain.ports.transient_blob_storage_port import (
    NullTransientBlobStorage,
    TransientBlobStoragePort,
)

__all__ = [
    "ArxivApiPort",
    "DeadLetterQueuePort",
    "EventEmitterPort",
    "HierarchicalPaperParquetSerializerPort",
    "NullDeadLetterQueue",
    "NullEventEmitter",
    "NullPaperLakeReader",
    "NullPaperVectorRepository",
    "NullParquetDataLakeStorage",
    "NullSpecterModelEmbedding",
    "NullStreamingEventProducer",
    "NullTransientBlobStorage",
    "PaperLakeReaderPort",
    "PaperVectorRepositoryPort",
    "ParquetDataLakeStoragePort",
    "PdfDownloaderPort",
    "PdfExtractorPort",
    "SpecterModelEmbeddingPort",
    "StreamingEventConsumerPort",
    "StreamingEventProducerPort",
    "TransientBlobStoragePort",
]
