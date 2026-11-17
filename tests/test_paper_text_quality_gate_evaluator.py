"""Unit tests for PaperTextQualityGateEvaluator."""

from __future__ import annotations

import unittest

from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)


class TestPaperTextQualityGateEvaluator(unittest.TestCase):
    def setUp(self) -> None:
        self.evaluator = PaperTextQualityGateEvaluator(min_tokens=50, min_density=0.80)

    def test_empty_text_rejected(self) -> None:
        res = self.evaluator.evaluate("")
        self.assertFalse(res.passed)
        self.assertEqual(res.reason, "EMPTY_SECTION_TEXT")

    def test_insufficient_tokens_rejected(self) -> None:
        short_text = "3.1 Methodology Overview. See Table 1 for details."
        res = self.evaluator.evaluate(short_text)
        self.assertFalse(res.passed)
        self.assertIn("INSUFFICIENT_TOKENS", res.reason)
        self.assertTrue(res.token_count < 50)

    def test_low_information_density_rejected(self) -> None:
        # High token count but citation/equation/punctuation soup with density < 0.80
        clutter_text = (
            "[1] [2] [3] (1) https://arxiv.org/abs/123 x = y + z / 2 "
            "[4] [5] [6] [7] [8] [9] [10] [11] [12] [13] [14] [15] [16] [17] "
            "[18] [19] [20] [21] [22] [23] [24] [25] [26] [27] [28] [29] [30] "
            "[31] [32] [33] [34] [35] [36] [37] [38] [39] [40] [41] [42] [43] "
            "[44] [45] [46] [47] [48] [49] [50] alpha beta gamma delta epsilon"
        )
        res = self.evaluator.evaluate(clutter_text)
        self.assertFalse(res.passed)
        self.assertTrue(res.density < 0.80)

    def test_valid_academic_text_accepted(self) -> None:
        valid_text = (
            "We formulate the neural graph architecture by parameterizing sparse attention operators across nodes. "
            "The training procedure optimizes the contrastive loss function using AdamW with cosine learning rate annealing. "
            "Mini-batches of size 128 are processed across 8 distributed GPU workers with gradient clipping at 1.0. "
            "Furthermore, ablation studies confirm that residual connections stabilize deep message-passing dynamics."
        )
        res = self.evaluator.evaluate(valid_text)
        self.assertTrue(res.passed)
        self.assertEqual(res.reason, "PASSED")
        self.assertTrue(res.token_count >= 50)
        self.assertTrue(res.density >= 0.80)


if __name__ == "__main__":
    unittest.main()
