"""Unit tests for Cross-Encoder reranker adapters."""

import unittest

from src.infrastructure.adapters.mock_cross_encoder_reranker_adapter import (
    MockCrossEncoderRerankerAdapter,
)
from src.infrastructure.adapters.sentence_transformers_cross_encoder_adapter import (
    SentenceTransformersCrossEncoderAdapter,
)


class TestCrossEncoderAdapter(unittest.TestCase):
    def test_mock_cross_encoder_scoring(self):
        adapter = MockCrossEncoderRerankerAdapter()
        query = "deep learning transformers"
        docs = [
            "A study on deep learning and transformer attention networks.",
            "Quantum physics of semiconductors and crystalline structures.",
        ]
        scores = adapter.score_pairs(query, docs)
        self.assertEqual(len(scores), 2)
        self.assertGreater(scores[0], scores[1])

    def test_sentence_transformers_adapter_fallback(self):
        adapter = SentenceTransformersCrossEncoderAdapter(
            model_name="nonexistent/fake-cross-encoder-model",
            fallback_to_mock=True,
        )
        query = "graph neural networks"
        docs = ["Graph neural networks for relational reasoning."]
        scores = adapter.score_pairs(query, docs)
        self.assertEqual(len(scores), 1)
        self.assertIsInstance(scores[0], float)


if __name__ == "__main__":
    unittest.main()
