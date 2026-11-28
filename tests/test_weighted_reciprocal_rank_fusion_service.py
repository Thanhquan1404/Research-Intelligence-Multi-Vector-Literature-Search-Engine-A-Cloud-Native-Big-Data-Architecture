"""Unit tests for WeightedReciprocalRankFusionService."""

import unittest

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)


class TestWeightedReciprocalRankFusionService(unittest.TestCase):
    def test_rrf_initialization_validation(self):
        # Valid parameters
        service = WeightedReciprocalRankFusionService(weight_abstract=0.4, weight_methods=0.6, k=60)
        self.assertEqual(service.weight_abstract, 0.4)
        self.assertEqual(service.weight_methods, 0.6)
        self.assertEqual(service.k, 60)

        # Negative weights
        with self.assertRaises(ValueError):
            WeightedReciprocalRankFusionService(weight_abstract=-0.1, weight_methods=0.6)

        # Zero total weight
        with self.assertRaises(ValueError):
            WeightedReciprocalRankFusionService(weight_abstract=0.0, weight_methods=0.0)

        # Invalid smoothing k
        with self.assertRaises(ValueError):
            WeightedReciprocalRankFusionService(k=0)

    def test_rrf_scoring_and_ranking(self):
        service = WeightedReciprocalRankFusionService(weight_abstract=0.4, weight_methods=0.6, k=60)

        cand_a = MultiVectorSearchCandidate(arxiv_id="paper_a", title="Paper A")
        cand_b = MultiVectorSearchCandidate(arxiv_id="paper_b", title="Paper B")

        # Abstract stream: paper_a (#1), paper_b (#2)
        abstract_stream = [cand_a, cand_b]

        # Method stream: paper_b (#1), paper_c (#2)
        cand_b_meth = MultiVectorSearchCandidate(arxiv_id="paper_b", title="Paper B", method_summary="Method B")
        cand_c_meth = MultiVectorSearchCandidate(arxiv_id="paper_c", title="Paper C", method_summary="Method C")
        method_stream = [cand_b_meth, cand_c_meth]

        fused = service.fuse(abstract_stream, method_stream, limit=10)

        self.assertEqual(len(fused), 3)
        self.assertEqual(fused[0].arxiv_id, "paper_b")
        self.assertEqual(fused[1].arxiv_id, "paper_c")
        self.assertEqual(fused[2].arxiv_id, "paper_a")

        self.assertEqual(fused[0].dense_abstract_rank, 2)
        self.assertEqual(fused[0].dense_method_rank, 1)
        self.assertIn("dense_abstract", fused[0].source_branches)
        self.assertIn("dense_method", fused[0].source_branches)
        self.assertEqual(fused[0].method_summary, "Method B")

    def test_rrf_limit_truncation(self):
        service = WeightedReciprocalRankFusionService(weight_abstract=0.5, weight_methods=0.5, k=60)
        abs_stream = [
            MultiVectorSearchCandidate(arxiv_id=f"p_{i}", title=f"Paper {i}") for i in range(10)
        ]
        fused = service.fuse(abs_stream, [], limit=3)
        self.assertEqual(len(fused), 3)

    def test_rrf_ignores_negative_method_similarity_candidates(self):
        service = WeightedReciprocalRankFusionService(weight_abstract=0.6, weight_methods=0.4, k=60)
        abs_top = MultiVectorSearchCandidate(
            arxiv_id="paper_abs",
            title="Abstract Top",
            dense_abstract_distance=0.1,
        )
        bad_meth = MultiVectorSearchCandidate(
            arxiv_id="paper_bad_meth",
            title="Negative Method Sim",
            dense_method_distance=1.45,
        )
        fused = service.fuse([abs_top], [bad_meth], limit=10)
        self.assertEqual([c.arxiv_id for c in fused], ["paper_abs"])


if __name__ == "__main__":
    unittest.main()
