"""Unit tests for MultiVectorSearchHandler orchestrator."""

import unittest
from typing import Sequence

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.search_candidate_quota_policy import (
    SearchCandidateQuotaPolicy,
)
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)


class DummyEmbeddingAdapter(SpecterModelEmbeddingPort):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 768 for _ in texts]

    def get_embedding_dimension(self) -> int:
        return 768


class DummyRetrieverAdapter(MultiVectorPaperRetrieverPort):
    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        return [
            MultiVectorSearchCandidate(
                arxiv_id="paper_1",
                title="Paper One",
                abstract_text="Abstract text one",
                dense_abstract_distance=0.15,
            ),
            MultiVectorSearchCandidate(
                arxiv_id="paper_2",
                title="Paper Two",
                abstract_text="Abstract text two",
                dense_abstract_distance=0.30,
            ),
            MultiVectorSearchCandidate(
                arxiv_id="paper_low_sim",
                title="Low Similarity Noise",
                abstract_text="Irrelevant abstract below 50%",
                dense_abstract_distance=0.60,
            ),
        ]

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        return [
            MultiVectorSearchCandidate(
                arxiv_id="paper_2",
                title="Paper Two",
                method_summary="Method summary two",
                dense_method_distance=0.20,
            ),
            MultiVectorSearchCandidate(
                arxiv_id="paper_3",
                title="Paper Three",
                method_summary="Method summary three",
                dense_method_distance=0.40,
            ),
        ]

    def search_by_text_bm25(
        self, query_text: str, limit: int = 10
    ) -> list[MultiVectorSearchCandidate]:
        return [
            MultiVectorSearchCandidate(
                arxiv_id="paper_sparse",
                title="Paper Sparse",
                abstract_text="Sparse abstract",
                sparse_score=3.5,
            )
        ]


class DummyCrossEncoderAdapter(CrossEncoderRerankerPort):
    def score_pairs(self, query: str, candidate_texts: Sequence[str]) -> list[float]:
        return [float(len(candidate_texts) - i) for i in range(len(candidate_texts))]


class TestMultiVectorSearchHandler(unittest.TestCase):
    def test_search_handler_end_to_end(self):
        handler = MultiVectorSearchHandler(
            embedding_port=DummyEmbeddingAdapter(),
            retriever_port=DummyRetrieverAdapter(),
            cross_encoder_port=DummyCrossEncoderAdapter(),
            rrf_service=WeightedReciprocalRankFusionService(0.4, 0.6, 60),
            quota_policy=SearchCandidateQuotaPolicy(),
            text_builder=PaperRepresentativeTextBuilder(),
        )

        request = MultiVectorSearchRequestDTO(query="transformer architecture", top_k=3)
        response = handler.handle(request)

        self.assertEqual(response.query, "transformer architecture")
        self.assertEqual(response.top_k, 3)
        self.assertEqual(response.quota_tier, "normal")
        self.assertEqual(response.candidates_evaluated, 5)
        self.assertEqual(len(response.results), 3)
        self.assertEqual(response.results[0].final_rank, 1)
        self.assertEqual([r.arxiv_id for r in response.results], ["paper_1", "paper_2", "paper_3"])
        self.assertGreater(response.results[0].similarity_score or 0.0, 0.5)
        self.assertGreaterEqual(
            response.results[0].similarity_score or 0.0,
            response.results[1].similarity_score or 0.0,
        )
        self.assertGreaterEqual(
            response.results[1].similarity_score or 0.0,
            response.results[2].similarity_score or 0.0,
        )
        self.assertIn("query_embedding_ms", response.timings_ms)
        self.assertIn("dense_retrieval_ms", response.timings_ms)
        self.assertIn("rrf_fusion_ms", response.timings_ms)
        self.assertIn("cross_encoder_ms", response.timings_ms)
        self.assertIn("total_ms", response.timings_ms)

    def test_filters_below_50_percent_and_sparse_only_and_sorts_desc(self):
        handler = MultiVectorSearchHandler(
            embedding_port=DummyEmbeddingAdapter(),
            retriever_port=DummyRetrieverAdapter(),
            cross_encoder_port=DummyCrossEncoderAdapter(),
            rrf_service=WeightedReciprocalRankFusionService(0.6, 0.4, 60),
            quota_policy=SearchCandidateQuotaPolicy(),
            text_builder=PaperRepresentativeTextBuilder(),
            min_similarity_score=0.50,
        )
        response = handler.handle(MultiVectorSearchRequestDTO(query="transformer architecture", top_k=10))
        ids = [r.arxiv_id for r in response.results]
        self.assertNotIn("paper_low_sim", ids)
        self.assertNotIn("paper_sparse", ids)
        sims = [r.similarity_score for r in response.results]
        self.assertEqual(sims, sorted(sims, reverse=True))
        self.assertTrue(all(s is not None and s > 0.50 for s in sims))

    def test_search_handler_high_load_quota(self):
        handler = MultiVectorSearchHandler(
            embedding_port=DummyEmbeddingAdapter(),
            retriever_port=DummyRetrieverAdapter(),
            cross_encoder_port=DummyCrossEncoderAdapter(),
            rrf_service=WeightedReciprocalRankFusionService(0.4, 0.6, 60),
            quota_policy=SearchCandidateQuotaPolicy(),
            text_builder=PaperRepresentativeTextBuilder(),
        )

        request = MultiVectorSearchRequestDTO(query="transformer architecture", top_k=2, force_high_load=True)
        response = handler.handle(request)

        self.assertEqual(response.quota_tier, "high_load")
        self.assertEqual(len(response.results), 2)


if __name__ == "__main__":
    unittest.main()
