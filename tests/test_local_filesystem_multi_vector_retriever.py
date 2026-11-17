"""Unit tests for LocalFilesystemMultiVectorRetrieverAdapter."""

import unittest

from src.infrastructure.adapters.local_filesystem_multi_vector_retriever_adapter import (
    LocalFilesystemMultiVectorRetrieverAdapter,
)


class TestLocalFilesystemMultiVectorRetrieverAdapter(unittest.TestCase):
    def test_local_retriever_dense_and_sparse_search(self):
        adapter = LocalFilesystemMultiVectorRetrieverAdapter("data/arxiv_processing")

        # 768-dim query vector
        query_vector = [0.01] * 768

        # 1. Abstract Search
        abs_candidates = adapter.search_by_abstract_vector(query_vector, limit=5)
        self.assertGreater(len(abs_candidates), 0)
        self.assertIsNotNone(abs_candidates[0].dense_abstract_distance)
        self.assertNotEqual(abs_candidates[0].arxiv_id, "")

        # 2. Method Search
        method_candidates = adapter.search_by_method_vector(query_vector, limit=5)
        self.assertGreater(len(method_candidates), 0)
        self.assertIsNotNone(method_candidates[0].dense_method_distance)

        # 3. Sparse BM25 / token match search
        sparse_candidates = adapter.search_by_text_bm25("learning inference", limit=5)
        self.assertGreater(len(sparse_candidates), 0)
        self.assertGreater(sparse_candidates[0].sparse_score, 0.0)


if __name__ == "__main__":
    unittest.main()
