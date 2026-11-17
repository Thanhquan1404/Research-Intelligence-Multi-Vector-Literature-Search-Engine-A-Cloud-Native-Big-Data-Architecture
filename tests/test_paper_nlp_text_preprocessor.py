"""Unit tests for paper NLP text preprocessor."""

from __future__ import annotations

import unittest

from src.domain.services.paper_nlp_text_preprocessor import (
    PaperNlpTextPreprocessor,
)


class TestPaperNlpTextPreprocessor(unittest.TestCase):
    def setUp(self) -> None:
        self.preprocessor = PaperNlpTextPreprocessor()

    def test_clean_text_normalizes_and_strips_citations(self) -> None:
        raw = "We evaluate on benchmark datasets [1, 3] and observe gains (Vaswani et al., 2017)."
        cleaned = self.preprocessor.clean_text(raw)
        self.assertNotIn("[1, 3]", cleaned)
        self.assertNotIn("Vaswani", cleaned)
        self.assertIn("We evaluate on benchmark datasets and observe gains.", cleaned)

    def test_clean_text_handles_empty_input(self) -> None:
        self.assertEqual(self.preprocessor.clean_text(""), "")
        self.assertEqual(self.preprocessor.clean_text("   \n\t  "), "")


if __name__ == "__main__":
    unittest.main()
