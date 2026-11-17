"""Unit tests for vector cosine mathematics."""

from __future__ import annotations

import math
import unittest

from src.shared.vector_cosine_math import (
    compute_centroid,
    cosine_distance,
    cosine_similarity,
    dot_product,
    l2_norm,
    l2_normalize,
)


class TestVectorCosineMath(unittest.TestCase):
    def test_dot_product_and_l2_norm(self) -> None:
        v1 = [3.0, 4.0]
        self.assertEqual(l2_norm(v1), 5.0)

        v2 = [1.0, 2.0]
        self.assertEqual(dot_product(v1, v2), 11.0)

    def test_l2_normalize(self) -> None:
        v = [3.0, 4.0]
        norm_v = l2_normalize(v)
        self.assertAlmostEqual(l2_norm(norm_v), 1.0, places=6)
        self.assertAlmostEqual(norm_v[0], 0.6, places=6)
        self.assertAlmostEqual(norm_v[1], 0.8, places=6)

        zero_norm = l2_normalize([0.0, 0.0])
        self.assertEqual(zero_norm, [0.0, 0.0])

    def test_cosine_similarity_and_distance(self) -> None:
        v1 = [1.0, 0.0]
        v2 = [1.0, 0.0]
        self.assertAlmostEqual(cosine_similarity(v1, v2), 1.0)
        self.assertAlmostEqual(cosine_distance(v1, v2), 0.0)

        v3 = [0.0, 1.0]
        self.assertAlmostEqual(cosine_similarity(v1, v3), 0.0)
        self.assertAlmostEqual(cosine_distance(v1, v3), 1.0)

        v4 = [-1.0, 0.0]
        self.assertAlmostEqual(cosine_similarity(v1, v4), -1.0)
        self.assertAlmostEqual(cosine_distance(v1, v4), 2.0)

    def test_compute_centroid(self) -> None:
        v1 = [1.0, 3.0]
        v2 = [3.0, 5.0]
        c = compute_centroid([v1, v2])
        self.assertEqual(c, [2.0, 4.0])


if __name__ == "__main__":
    unittest.main()
