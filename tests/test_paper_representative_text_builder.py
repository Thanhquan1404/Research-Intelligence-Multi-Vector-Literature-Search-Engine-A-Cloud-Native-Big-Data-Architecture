"""Unit tests for PaperRepresentativeTextBuilder."""

import unittest

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)


class TestPaperRepresentativeTextBuilder(unittest.TestCase):
    def test_standard_title_and_abstract(self):
        builder = PaperRepresentativeTextBuilder()
        candidate = MultiVectorSearchCandidate(
            arxiv_id="2405.0001",
            title="Attention Is All You Need",
            abstract_text="The dominant sequence transduction models are based on complex recurrent or convolutional neural networks.",
        )
        rep_text = builder.build_representative_text(candidate)
        self.assertTrue(rep_text.startswith("Attention Is All You Need. The dominant sequence transduction"))

    def test_fallback_to_method_when_abstract_too_short(self):
        builder = PaperRepresentativeTextBuilder(min_abstract_len=20)
        candidate = MultiVectorSearchCandidate(
            arxiv_id="2405.0002",
            title="Graph Transformers",
            abstract_text="Short abstract",  # 14 chars < 20
            method_summary="We propose a specialized Laplacian positional encoding framework.",
        )
        rep_text = builder.build_representative_text(candidate)
        self.assertIn("[Methodology]", rep_text)
        self.assertIn("Laplacian positional encoding", rep_text)

    def test_fallback_to_title_only(self):
        builder = PaperRepresentativeTextBuilder()
        candidate = MultiVectorSearchCandidate(
            arxiv_id="2405.0003",
            title="Foundations of Machine Learning",
            abstract_text="",
            method_summary="",
        )
        rep_text = builder.build_representative_text(candidate)
        self.assertEqual(rep_text, "Foundations of Machine Learning")

    def test_truncation_on_max_chars(self):
        builder = PaperRepresentativeTextBuilder(max_chars=50)
        candidate = MultiVectorSearchCandidate(
            arxiv_id="2405.0004",
            title="Very Long Title That Needs Extensive Investigation",
            abstract_text="Extremely detailed and verbose abstract covering multi-paragraph explanations.",
        )
        rep_text = builder.build_representative_text(candidate)
        self.assertLessEqual(len(rep_text), 50)


if __name__ == "__main__":
    unittest.main()
