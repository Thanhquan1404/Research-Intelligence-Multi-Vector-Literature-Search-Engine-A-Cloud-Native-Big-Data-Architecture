"""Unit and contract tests for FastAPI Storage Telemetry endpoints.

Validates that all 4 split storage endpoints comply with Rule 8 API contract boundaries:
1. GET /api/v1/storage/domain-utilization
2. GET /api/v1/storage/minio-buckets
3. GET /api/v1/storage/postgres-tables
4. GET /api/v1/storage/vector-indexes
"""

from __future__ import annotations

import unittest

from src.api.controller.v1.storage.StorageDomainUtilizationEndpoint import (
    get_storage_domain_utilization_endpoint,
)
from src.api.controller.v1.storage.MinioBucketsBreakdownEndpoint import (
    get_minio_buckets_endpoint,
)
from src.api.controller.v1.storage.PostgresTableFootprintEndpoint import (
    get_postgres_tables_endpoint,
)
from src.api.controller.v1.storage.VectorIndexFootprintEndpoint import (
    get_vector_indexes_endpoint,
)
from src.application.Features.storage.StorageDomainUtilizationHandler import (
    StorageDomainUtilizationHandler,
)
from src.application.Features.storage.MinioBucketsBreakdownHandler import (
    MinioBucketsBreakdownHandler,
)
from src.application.Features.storage.PostgresTableFootprintHandler import (
    PostgresTableFootprintHandler,
)
from src.application.Features.storage.VectorIndexFootprintHandler import (
    VectorIndexFootprintHandler,
)


class TestStorageEndpoints(unittest.TestCase):
    """Test suite validating response envelopes and Rule 8 dynamic data boundaries."""

    def test_domain_utilization_endpoint(self) -> None:
        """Verify storage domain quota utilization returns 200 and adheres to Rule 8."""
        handler = StorageDomainUtilizationHandler()
        res = get_storage_domain_utilization_endpoint(handler=handler)

        # Standard envelope check
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
        self.assertIn("Storage domain", res.message)
        self.assertTrue(res.timestamp)
        self.assertTrue(res.correlation_id.startswith("req-domain-"))

        # Rule 8: Raw PDFs, Parquet Lake, pgvector have actual consumption, NO fake quotas
        data = res.data
        self.assertGreater(data.raw_pdf_bucket.bytes, 0)
        self.assertGreater(data.raw_pdf_bucket.object_count, 0)
        self.assertFalse(hasattr(data.raw_pdf_bucket, "quota_bytes"))
        self.assertFalse(hasattr(data.raw_pdf_bucket, "usage_pct"))

        self.assertGreater(data.parquet_lake_bucket.bytes, 0)
        self.assertFalse(hasattr(data.parquet_lake_bucket, "quota_bytes"))
        self.assertFalse(hasattr(data.parquet_lake_bucket, "usage_pct"))

        self.assertGreater(data.pgvector_store.total_bytes, 0)
        self.assertFalse(hasattr(data.pgvector_store, "quota_bytes"))
        self.assertFalse(hasattr(data.pgvector_store, "usage_pct"))

        # Rule 8: ONLY Ubuntu VM Host Disk provides total capacity and usage percentage
        self.assertEqual(data.vm_host_disk.vm_name, "ngan-VM")
        self.assertGreater(data.vm_host_disk.total_bytes, 0)
        self.assertGreater(data.vm_host_disk.used_bytes, 0)
        self.assertGreater(data.vm_host_disk.available_bytes, 0)
        self.assertGreater(data.vm_host_disk.used_pct, 0.0)
        self.assertLessEqual(data.vm_host_disk.used_pct, 100.0)

    def test_minio_buckets_breakdown_endpoint(self) -> None:
        """Verify MinIO bucket analytics endpoint returns expected buckets and bytes."""
        handler = MinioBucketsBreakdownHandler()
        res = get_minio_buckets_endpoint(handler=handler)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
        self.assertTrue(res.data.endpoint)
        self.assertEqual(res.data.total_buckets, 3)
        self.assertEqual(len(res.data.buckets), 3)

        bucket_names = [b.name for b in res.data.buckets]
        self.assertIn("raw-arxiv-pdfs", bucket_names)
        self.assertIn("arxiv-parquet-lake", bucket_names)
        self.assertIn("arxiv-models", bucket_names)

        raw_b = next(b for b in res.data.buckets if b.name == "raw-arxiv-pdfs")
        self.assertEqual(raw_b.object_count, 3512)
        self.assertGreater(raw_b.bytes, 0)

    def test_postgres_table_footprint_endpoint(self) -> None:
        """Verify PostgreSQL table disk footprint endpoint returns table relations."""
        handler = PostgresTableFootprintHandler()
        res = get_postgres_tables_endpoint(handler=handler)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
        self.assertEqual(res.data.database, "arxiv_vectors")
        self.assertEqual(len(res.data.tables), 2)

        table_names = [t.table_name for t in res.data.tables]
        self.assertIn("arxiv_paper_embeddings", table_names)
        self.assertIn("arxiv_paper_chunks", table_names)

        embeddings_tbl = next(
            t for t in res.data.tables if t.table_name == "arxiv_paper_embeddings"
        )
        self.assertEqual(embeddings_tbl.row_count, 3512)
        self.assertEqual(
            embeddings_tbl.total_bytes,
            embeddings_tbl.data_bytes + embeddings_tbl.index_bytes,
        )

    def test_vector_index_footprint_endpoint(self) -> None:
        """Verify vector and FTS index footprint endpoint returns HNSW and GIN indexes."""
        handler = VectorIndexFootprintHandler()
        res = get_vector_indexes_endpoint(handler=handler)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
        self.assertEqual(res.data.total_indexes, 4)
        self.assertGreater(res.data.total_index_bytes, 0)

        index_names = [idx.index_name for idx in res.data.indexes]
        self.assertIn("idx_arxiv_paper_vector_hnsw", index_names)
        self.assertIn("idx_arxiv_chunks_fts_gin", index_names)

        hnsw_idx = next(
            idx for idx in res.data.indexes if idx.index_name == "idx_arxiv_paper_vector_hnsw"
        )
        self.assertEqual(hnsw_idx.index_type, "HNSW_COSINE")
        self.assertTrue(hnsw_idx.in_memory)


if __name__ == "__main__":
    unittest.main()
