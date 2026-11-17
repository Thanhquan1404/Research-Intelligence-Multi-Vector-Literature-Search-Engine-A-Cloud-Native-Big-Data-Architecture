"""Unit tests for VectorMathematicalIntegrityGate."""

from __future__ import annotations

import math
import unittest

from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)


class TestVectorMathematicalIntegrityGate(unittest.TestCase):
    def setUp(self) -> None:
        self.gate = VectorMathematicalIntegrityGate(expected_dimension=768)

    def test_valid_unit_vector_passes(self) -> None:
        val = 1.0 / math.sqrt(768)
        vec = [val] * 768
        res = self.gate.validate(vec)
        self.assertTrue(res.passed)
        self.assertEqual(res.reason, "PASSED")
        self.assertEqual(res.dimension, 768)

    def test_dimension_mismatch_rejected(self) -> None:
        vec = [1.0] * 512
        res = self.gate.validate(vec)
        self.assertFalse(res.passed)
        self.assertIn("DIMENSIONALITY_MISMATCH", res.reason)

    def test_nan_detected_rejected(self) -> None:
        val = 1.0 / math.sqrt(768)
        vec = [val] * 768
        vec[42] = float("nan")
        res = self.gate.validate(vec)
        self.assertFalse(res.passed)
        self.assertIn("NAN_DETECTED", res.reason)

    def test_infinity_detected_rejected(self) -> None:
        val = 1.0 / math.sqrt(768)
        vec = [val] * 768
        vec[100] = float("inf")
        res = self.gate.validate(vec)
        self.assertFalse(res.passed)
        self.assertIn("INFINITY_DETECTED", res.reason)

    def test_zero_vector_rejected(self) -> None:
        vec = [0.0] * 768
        res = self.gate.validate(vec)
        self.assertFalse(res.passed)
        self.assertIn("ZERO_VECTOR_FORBIDDEN", res.reason)

    def test_unnormalized_vector_rejected(self) -> None:
        vec = [1.0] * 768  # norm is sqrt(768) ~ 27.7
        res = self.gate.validate(vec)
        self.assertFalse(res.passed)
        self.assertIn("NON_UNIT_NORM", res.reason)


if __name__ == "__main__":
    unittest.main()
