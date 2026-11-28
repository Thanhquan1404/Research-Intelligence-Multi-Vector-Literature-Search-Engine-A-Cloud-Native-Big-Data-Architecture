"""Unit tests for FastAPI MultiVectorSearchEndpoint."""

import unittest

from fastapi import HTTPException
from src.api.controller.v1.search.MultiVectorSearchEndpoint import (
    download_paper_pdf_from_minio_endpoint,
    search_multi_vector_endpoint,
)
from src.domain.ports.transient_blob_storage_port import NullTransientBlobStorage
from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.search_candidate_quota_policy import (
    SearchCandidateQuotaPolicy,
)
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)
from tests.test_multi_vector_search_handler import (
    DummyCrossEncoderAdapter,
    DummyEmbeddingAdapter,
    DummyRetrieverAdapter,
)


def _build_test_handler() -> MultiVectorSearchHandler:
    return MultiVectorSearchHandler(
        embedding_port=DummyEmbeddingAdapter(),
        retriever_port=DummyRetrieverAdapter(),
        cross_encoder_port=DummyCrossEncoderAdapter(),
        rrf_service=WeightedReciprocalRankFusionService(0.4, 0.6, 60),
        quota_policy=SearchCandidateQuotaPolicy(),
        text_builder=PaperRepresentativeTextBuilder(),
    )


class TestMultiVectorSearchEndpoint(unittest.TestCase):
    def test_endpoint_success(self):
        handler = _build_test_handler()
        request_dto = MultiVectorSearchRequestDTO(query="transformer architecture", top_k=2)
        envelope = search_multi_vector_endpoint(request_dto, handler=handler)

        self.assertEqual(envelope.status_code, 200)
        self.assertTrue(envelope.success)
        assert envelope.data is not None
        self.assertEqual(envelope.data.query, "transformer architecture")
        self.assertEqual(envelope.data.top_k, 2)
        self.assertEqual(len(envelope.data.results), 2)
        self.assertTrue(hasattr(envelope.data.results[0], "abstract_text"))
        self.assertTrue(hasattr(envelope.data.results[0], "chunk_count"))
        self.assertTrue(hasattr(envelope.data.results[0], "similarity_score"))

    def test_endpoint_validation_error_mapped_to_http_422(self):
        handler = _build_test_handler()
        # Query is empty string -> fails validator
        request_dto = MultiVectorSearchRequestDTO(query="   ", top_k=5)
        with self.assertRaises(HTTPException) as exc_info:
            search_multi_vector_endpoint(request_dto, handler=handler)

        self.assertEqual(exc_info.exception.status_code, 422)
        self.assertIn("cannot be empty or purely whitespace", exc_info.exception.detail)

    def test_download_paper_pdf_from_minio_endpoint(self):
        blob_store = NullTransientBlobStorage()
        blob_store.put_blob("raw-arxiv-pdfs", "raw/2611.34762v1.pdf", b"%PDF-1.7 test")

        resp = download_paper_pdf_from_minio_endpoint(
            arxiv_id="2611.34762v1",
            storage_ctx=(blob_store, "raw-arxiv-pdfs"),
        )
        self.assertEqual(resp.media_type, "application/pdf")
        self.assertEqual(resp.body, b"%PDF-1.7 test")

        with self.assertRaises(HTTPException) as not_found:
            download_paper_pdf_from_minio_endpoint(
                arxiv_id="9999.99999v1",
                storage_ctx=(blob_store, "raw-arxiv-pdfs"),
            )
        self.assertEqual(not_found.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
