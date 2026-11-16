"""Unit tests for paper embedding aggregator."""

from __future__ import annotations

import unittest

from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.services.paper_embedding_aggregator import (
    PaperEmbeddingAggregator,
)
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)
from src.shared.vector_cosine_math import l2_norm


class TestPaperEmbeddingAggregator(unittest.TestCase):
    def setUp(self) -> None:
        self.gate_3d = VectorMathematicalIntegrityGate(expected_dimension=3)
        self.aggregator_3d = PaperEmbeddingAggregator(
            alpha=0.6, integrity_gate=self.gate_3d
        )
        self.aggregator_768 = PaperEmbeddingAggregator(alpha=0.6)

    def test_aggregate_fuses_abstract_and_chunks_with_unit_norm(self) -> None:
        abstract_vec = [1.0, 0.0, 0.0]
        chunk1 = PaperSemanticChunk(
            chunk_id="c1",
            arxiv_id="2405.0001",
            section_heading="Methods",
            imrad_role="methods",
            chunk_index=0,
            chunk_text="text1",
            token_count=10,
            vector=[0.0, 1.0, 0.0],
        )
        chunk2 = PaperSemanticChunk(
            chunk_id="c2",
            arxiv_id="2405.0001",
            section_heading="Methods",
            imrad_role="methods",
            chunk_index=1,
            chunk_text="text2",
            token_count=12,
            vector=[0.0, 1.0, 0.0],
        )

        record = self.aggregator_3d.aggregate(
            arxiv_id="2405.0001",
            title="Test Paper",
            primary_category="cs.AI",
            abstract_vector=abstract_vec,
            chunks=[chunk1, chunk2],
        )

        self.assertEqual(record.arxiv_id, "2405.0001")
        self.assertEqual(record.chunk_count, 2)
        # All three vectors must have unit L2 norm
        self.assertAlmostEqual(l2_norm(record.paper_vector), 1.0, places=5)
        self.assertAlmostEqual(l2_norm(record.abstract_vector), 1.0, places=5)
        self.assertIsNotNone(record.method_vector)
        self.assertAlmostEqual(l2_norm(record.method_vector), 1.0, places=5)

    def test_aggregate_768_dimension_and_none_chunks(self) -> None:
        abstract_vec = [1.0] + [0.0] * 767
        record = self.aggregator_768.aggregate(
            arxiv_id="2405.0002",
            title="Fallback Abstract Only",
            primary_category="cs.CL",
            abstract_vector=abstract_vec,
            chunks=[],
        )
        self.assertEqual(record.arxiv_id, "2405.0002")
        self.assertIsNone(record.method_vector)
        self.assertEqual(len(record.paper_vector), 768)
        self.assertAlmostEqual(l2_norm(record.paper_vector), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
