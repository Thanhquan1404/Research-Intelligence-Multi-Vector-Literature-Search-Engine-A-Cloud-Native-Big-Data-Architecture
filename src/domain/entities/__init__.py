"""Pure domain entities for the arXiv pipeline."""

from __future__ import annotations

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.dead_letter_queue_record import DeadLetterQueueRecord
from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.object_storage_blob_descriptor import (
    ObjectStorageBlobDescriptor,
)
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.entities.paper_quality_gate_result import QualityGateResult
from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.entities.streaming_pipeline_event import StreamingPipelineEvent

__all__ = [
    "DeadLetterQueueRecord",
    "IngestRecord",
    "ObjectStorageBlobDescriptor",
    "PaperMetadata",
    "PaperSemanticChunk",
    "PaperVectorRecord",
    "QualityGateResult",
    "Section",
    "StreamingPipelineEvent",
]
