"""Unit tests for shared text utilities."""

from __future__ import annotations

import unittest

from shared.text_utils import fuzzy_match, norm_text, repair_encoding, sha1_digest, slugify


class TextUtilsTests(unittest.TestCase):
    def test_repair_encoding_fixes_cp1251_utf8_mojibake(self) -> None:
        clean = "Hello — world ∑ α"
        corrupted = clean.encode("utf-8").decode("cp1251")
        self.assertEqual(repair_encoding(corrupted), clean)

    def test_repair_encoding_leaves_clean_text_intact(self) -> None:
        text = "Standard ASCII & Unicode — test"
        self.assertEqual(repair_encoding(text), text)
        self.assertEqual(repair_encoding(""), "")

    def test_norm_text_and_fuzzy_match(self) -> None:
        self.assertEqual(norm_text("3.2. Experiments & Setup!"), "3 2 experiments & setup")
        self.assertTrue(fuzzy_match("introduction", "introduction"))
        self.assertTrue(fuzzy_match("related work", "related work on llms"))
        self.assertFalse(fuzzy_match("intr", "introduction"))
        self.assertFalse(fuzzy_match("methods", "completely different heading exceeding limit"))

    def test_slugify_and_sha1(self) -> None:
        self.assertEqual(slugify("2611.13912v1"), "2611_13912v1")
        self.assertEqual(len(sha1_digest("https://arxiv.org/pdf/2611.13912v1.pdf")), 10)


if __name__ == "__main__":
    unittest.main()
