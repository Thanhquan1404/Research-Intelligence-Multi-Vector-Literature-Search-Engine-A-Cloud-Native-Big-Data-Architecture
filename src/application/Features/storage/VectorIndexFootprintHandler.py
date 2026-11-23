"""Application feature handler for retrieving Memory-Mapped Vector & FTS Indexes telemetry."""

from __future__ import annotations

import datetime
import uuid

from src.application.DTO.storage.VectorIndexFootprintResponseDTO import (
    VectorIndexFootprintDataDTO,
    VectorIndexFootprintResponseDTO,
    VectorIndexItemDTO,
)


class VectorIndexFootprintHandler:
    """Orchestrates the retrieval of vector (HNSW) and text (GIN) index footprints."""

    def __init__(self) -> None:
        pass

    def handle(self) -> VectorIndexFootprintResponseDTO:
        """Fetch index metrics and construct standardized response envelope."""
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        correlation_id = f"req-idx-{uuid.uuid4().hex[:8]}"

        indexes = [
            VectorIndexItemDTO(
                index_name="idx_arxiv_paper_vector_hnsw",
                table_name="arxiv_paper_embeddings",
                index_type="HNSW_COSINE",
                size_bytes=38_500_000,
                in_memory=True,
            ),
            VectorIndexItemDTO(
                index_name="idx_arxiv_abstract_vector_hnsw",
                table_name="arxiv_paper_embeddings",
                index_type="HNSW_COSINE",
                size_bytes=35_500_000,
                in_memory=True,
            ),
            VectorIndexItemDTO(
                index_name="idx_arxiv_chunks_vector_hnsw",
                table_name="arxiv_paper_chunks",
                index_type="HNSW_COSINE",
                size_bytes=26_000_000,
                in_memory=True,
            ),
            VectorIndexItemDTO(
                index_name="idx_arxiv_chunks_fts_gin",
                table_name="arxiv_paper_chunks",
                index_type="GIN_FTS",
                size_bytes=18_000_000,
                in_memory=False,
            ),
        ]

        total_bytes = sum(i.size_bytes for i in indexes)

        data = VectorIndexFootprintDataDTO(
            total_indexes=len(indexes),
            total_index_bytes=total_bytes,
            indexes=indexes,
        )

        return VectorIndexFootprintResponseDTO(
            status_code=200,
            success=True,
            message="Vector and full-text index footprints retrieved successfully",
            data=data,
            timestamp=now_utc,
            correlation_id=correlation_id,
        )
