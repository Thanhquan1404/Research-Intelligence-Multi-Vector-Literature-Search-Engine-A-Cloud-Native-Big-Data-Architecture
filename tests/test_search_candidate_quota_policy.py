"""Unit tests for SearchCandidateQuotaPolicy."""

import unittest

from src.domain.services.search_candidate_quota_policy import (
    SearchCandidateQuotaPolicy,
)


class TestSearchCandidateQuotaPolicy(unittest.TestCase):
    def test_normal_tier_allocation(self):
        policy = SearchCandidateQuotaPolicy(
            normal_dense=30,
            normal_sparse=10,
            high_load_dense=15,
            high_load_sparse=5,
            concurrency_threshold=10,
            extreme_concurrency_threshold=50,
        )
        alloc = policy.evaluate(active_concurrency=2, force_high_load=False)
        self.assertEqual(alloc.tier, "normal")
        self.assertEqual(alloc.dense_quota, 30)
        self.assertEqual(alloc.sparse_quota, 10)
        self.assertEqual(alloc.total_quota, 40)
        self.assertFalse(alloc.bypass_cross_encoder)

    def test_force_high_load_tier_allocation(self):
        policy = SearchCandidateQuotaPolicy()
        alloc = policy.evaluate(active_concurrency=0, force_high_load=True)
        self.assertEqual(alloc.tier, "high_load")
        self.assertEqual(alloc.dense_quota, 15)
        self.assertEqual(alloc.sparse_quota, 5)
        self.assertEqual(alloc.total_quota, 20)
        self.assertFalse(alloc.bypass_cross_encoder)

    def test_concurrency_surge_tier_allocation(self):
        policy = SearchCandidateQuotaPolicy(concurrency_threshold=10)
        alloc = policy.evaluate(active_concurrency=12)
        self.assertEqual(alloc.tier, "high_load")
        self.assertEqual(alloc.dense_quota, 15)
        self.assertEqual(alloc.sparse_quota, 5)
        self.assertFalse(alloc.bypass_cross_encoder)

    def test_extreme_concurrency_bypass(self):
        policy = SearchCandidateQuotaPolicy(extreme_concurrency_threshold=50)
        alloc = policy.evaluate(active_concurrency=55)
        self.assertEqual(alloc.tier, "extreme_load")
        self.assertTrue(alloc.bypass_cross_encoder)

    def test_default_normal_quota_supports_recall_at_100(self):
        policy = SearchCandidateQuotaPolicy()
        alloc = policy.evaluate(active_concurrency=0)
        self.assertEqual(alloc.dense_quota, 150)
        self.assertEqual(alloc.sparse_quota, 50)
        self.assertEqual(alloc.total_quota, 200)


if __name__ == "__main__":
    unittest.main()
