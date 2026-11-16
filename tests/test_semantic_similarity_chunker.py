"""Unit tests for semantic similarity chunker."""

from __future__ import annotations

import unittest

from src.domain.services.semantic_similarity_chunker import (
    SemanticSimilarityChunker,
)
from src.shared.vector_cosine_math import l2_norm


class TestSemanticSimilarityChunker(unittest.TestCase):
    def setUp(self) -> None:
        self.chunker = SemanticSimilarityChunker(
            strategy="fixed",
            fixed_threshold=0.5,
            min_tokens=5,
            max_tokens=30,
        )

    def test_split_into_sentences_preserves_abbreviations(self) -> None:
        text = (
            "We employ modern techniques e.g. transformers and diffusion. "
            "Prior work by Smith et al. proved this hypothesis. "
            "As depicted in Fig. 2, the error rate drops."
        )
        sentences = self.chunker.split_into_sentences(text)
        self.assertEqual(len(sentences), 3)
        self.assertIn("e.g. transformers", sentences[0])
        self.assertIn("Smith et al. proved", sentences[1])
        self.assertIn("Fig. 2, the error", sentences[2])

    def test_chunk_section_groups_sentences_and_normalizes(self) -> None:
        text = (
            "Sentence one describes the baseline model. "
            "Sentence two explains the loss convergence. "
            "Sentence three changes the topic completely to dataset statistics."
        )

        def mock_embed(texts: list[str]) -> list[list[float]]:
            # Return distinct 4-dim vectors based on index
            vectors = []
            for t in texts:
                if "Sentence one" in t or "Sentence two" in t:
                    vectors.append([1.0, 0.0, 0.0, 0.0])
                else:
                    vectors.append([0.0, 1.0, 0.0, 0.0])
            return vectors

        chunks = self.chunker.chunk_section(
            arxiv_id="2405.0001",
            section_heading="Methodology",
            imrad_role="methods",
            text=text,
            embed_fn=mock_embed,
        )

        self.assertTrue(len(chunks) >= 1)
        for c in chunks:
            self.assertEqual(c.arxiv_id, "2405.0001")
            self.assertEqual(c.imrad_role, "methods")
            self.assertAlmostEqual(l2_norm(c.vector), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
