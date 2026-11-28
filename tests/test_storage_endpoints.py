"""Unit and contract tests for FastAPI Storage Telemetry endpoints.

Validates that all 4 split storage endpoints comply with Rule 8 API contract boundaries:
1. GET /api/v1/storage/domain-utilization
2. GET /api/v1/storage/minio-buckets
3. GET /api/v1/storage/postgres-tables
4. GET /api/v1/storage/vector-indexes
"""

from __future__ import annotations

import unittest
from typing import Any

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
from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort
from src.domain.ports.postgres_storage_telemetry_port import (
    PostgresStorageTelemetryPort,
)


class DummyMinioStorageTelemetryPort(MinioStorageTelemetryPort):
    def get_bucket_telemetry(self, bucket_name: str) -> dict[str, Any]:
        return {
            "name": bucket_name,
            "bytes": 14_680_000_000 if "pdf" in bucket_name else 438_000_000,
            "object_count": 3512,
            "last_ingested_at": "2026-11-21T08:09:12Z",
        }

    def list_all_buckets_telemetry(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "raw-arxiv-pdfs",
                "bytes": 14_680_000_000,
                "object_count": 3512,
                "avg_size_bytes": 4180000,
                "last_ingested_at": "2026-11-21T08:09:12Z",
                "format": "None (Raw PDF Binary)",
            },
            {
                "name": "arxiv-parquet-lake",
                "bytes": 438_000_000,
                "object_count": 3512,
                "avg_size_bytes": 124700,
                "last_ingested_at": "2026-11-21T08:09:15Z",
                "format": "Snappy Columnar (3.4x)",
            },
            {
                "name": "arxiv-models",
                "bytes": 840_000_000,
                "object_count": 2,
                "avg_size_bytes": 420000000,
                "last_ingested_at": "2026-11-19T14:20:00Z",
                "format": "PyTorch Checkpoint",
            },
        ]


class DummyPostgresStorageTelemetryPort(PostgresStorageTelemetryPort):
    def get_table_footprints(self) -> list[dict[str, Any]]:
        return [
            {
                "table_name": "arxiv_paper_embeddings",
                "row_count": 3512,
                "data_bytes": 198_000_000,
                "index_bytes": 74_000_000,
                "total_bytes": 272_000_000,
                "notes": "768-dim SPECTER2 Paper & Abstract Vectors",
            },
            {
                "table_name": "arxiv_paper_chunks",
                "row_count": 14048,
                "data_bytes": 512_000_000,
                "index_bytes": 44_000_000,
                "total_bytes": 556_000_000,
                "notes": "Semantic sections (Methodology, Experiments)",
            },
        ]

    def get_vector_index_footprints(self) -> list[dict[str, Any]]:
        return [
            {
                "index_name": "idx_arxiv_paper_vector_hnsw",
                "table_name": "arxiv_paper_embeddings",
                "index_type": "HNSW_COSINE",
                "size_bytes": 38_500_000,
            },
            {
                "index_name": "idx_arxiv_chunks_fts_gin",
                "table_name": "arxiv_paper_chunks",
                "index_type": "GIN_FTS",
                "size_bytes": 18_000_000,
            },
        ]

    def get_pgvector_domain_summary(self) -> dict[str, Any]:
        return {
            "embeddings_rows": 3512,
            "embeddings_bytes": 198_000_000,
            "chunks_rows": 14048,
            "chunks_bytes": 512_000_000,
            "indexes_bytes": 118_000_000,
            "total_bytes": 828_000_000,
        }


class TestStorageEndpoints(unittest.TestCase):
    """Test suite validating response envelopes and Rule 8 dynamic data boundaries."""

    def test_domain_utilization_endpoint(self) -> None:
        """Verify storage domain quota utilization returns 200, adheres to Rule 8, and omits vm_host_disk."""
        handler = StorageDomainUtilizationHandler(
            minio_port=DummyMinioStorageTelemetryPort(),
            postgres_port=DummyPostgresStorageTelemetryPort(),
        )
        res = get_storage_domain_utilization_endpoint(handler=handler)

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

        # vm_host_disk is removed from domain utilization payload
        self.assertFalse(hasattr(data, "vm_host_disk"))

    def test_minio_buckets_breakdown_endpoint(self) -> None:
        """Verify MinIO bucket analytics endpoint returns expected buckets and bytes."""
        handler = MinioBucketsBreakdownHandler(
            minio_port=DummyMinioStorageTelemetryPort()
        )
        res = get_minio_buckets_endpoint(handler=handler)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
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
        handler = PostgresTableFootprintHandler(
            postgres_port=DummyPostgresStorageTelemetryPort()
        )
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
        """Verify vector and FTS index footprint endpoint returns HNSW and GIN indexes without in_memory."""
        handler = VectorIndexFootprintHandler(
            postgres_port=DummyPostgresStorageTelemetryPort()
        )
        res = get_vector_indexes_endpoint(handler=handler)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.success)
        self.assertEqual(res.data.total_indexes, 2)
        self.assertGreater(res.data.total_index_bytes, 0)

        index_names = [idx.index_name for idx in res.data.indexes]
        self.assertIn("idx_arxiv_paper_vector_hnsw", index_names)
        self.assertIn("idx_arxiv_chunks_fts_gin", index_names)

        hnsw_idx = next(
            idx for idx in res.data.indexes if idx.index_name == "idx_arxiv_paper_vector_hnsw"
        )
        self.assertEqual(hnsw_idx.index_type, "HNSW_COSINE")
        # in_memory is removed
        self.assertFalse(hasattr(hnsw_idx, "in_memory"))


if __name__ == "__main__":
    unittest.main()
