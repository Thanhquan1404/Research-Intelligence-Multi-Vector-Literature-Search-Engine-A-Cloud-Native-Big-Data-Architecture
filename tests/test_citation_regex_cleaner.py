"""Unit tests for citation regex cleaner."""

from __future__ import annotations

import unittest

from src.shared.citation_regex_cleaner import clean_citation_and_boilerplate


class TestCitationRegexCleaner(unittest.TestCase):
    def test_strip_numeric_citations(self) -> None:
        raw = "Our architecture follows [1] and [2, 3, 5] with residual layers [10-14]."
        cleaned = clean_citation_and_boilerplate(raw)
        self.assertNotIn("[1]", cleaned)
        self.assertNotIn("[2, 3, 5]", cleaned)
        self.assertNotIn("[10-14]", cleaned)
        self.assertIn("Our architecture follows and with residual layers.", cleaned)

    def test_strip_author_year_citations(self) -> None:
        raw = (
            "As demonstrated by (Vaswani et al., 2017), self-attention scales linearly. "
            "Optimization uses AdamW (Loshchilov & Hutter, 2019)."
        )
        cleaned = clean_citation_and_boilerplate(raw)
        self.assertNotIn("Vaswani", cleaned)
        self.assertNotIn("Loshchilov", cleaned)
        self.assertIn("As demonstrated by, self-attention scales linearly.", cleaned)

    def test_strip_section_numbers_and_equations(self) -> None:
        raw = (
            "3.1 Methodology Overview\n"
            "We define the objective function as (1).\n"
            "IV. EXPERIMENTAL EVALUATION\n"
            "Benchmarks are reported."
        )
        cleaned = clean_citation_and_boilerplate(raw)
        self.assertNotIn("3.1", cleaned)
        self.assertNotIn("IV.", cleaned)
        self.assertNotIn("(1)", cleaned)
        self.assertTrue(cleaned.startswith("Methodology Overview"))


if __name__ == "__main__":
    unittest.main()
