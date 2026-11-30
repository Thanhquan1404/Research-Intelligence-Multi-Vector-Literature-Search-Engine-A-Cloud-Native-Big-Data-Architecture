"""Unit & offline integration tests for Priority Plan 2 (10,000 -> 100,000 scaling)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.application.use_cases.run_arxiv_100k_scale_use_case import (
    RunArxiv100kScaleUseCase,
    build_arxiv_quarterly_windows,
)
from src.application.use_cases.run_litsearch_benchmark_use_case import (
    RunLitSearchBenchmarkUseCase,
)
from src.domain.entities.arxiv_100k_scale_entities import VmDiskCapacitySnapshot
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.entities.ingestion_worker_state import (
    PipelineReadinessReport,
    PipelineStageProbeResult,
)
from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort
from src.domain.ports.litsearch_dataset_port import LitSearchDatasetPort
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.parquet_data_lake_storage_port import ParquetDataLakeStoragePort
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.ports.vm_disk_capacity_probe_port import VmDiskCapacityProbePort
from src.domain.services.arxiv_atom_metadata_structuring_service import (
    ArxivAtomMetadataStructuringService,
)
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.search_candidate_quota_policy import SearchCandidateQuotaPolicy
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)
from src.infrastructure.adapters.arxiv_atom_api_http_client import ArxivApiClient
from src.infrastructure.adapters.minio_s3_storage_telemetry_adapter import (
    MinioS3StorageTelemetryAdapter,
)
from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)


class _DummyLitSearchDataset(LitSearchDatasetPort):
    def load_queries(self) -> list[dict[str, Any]]:
        return [{"query_id": 0, "query": "test query", "paper_id": ["p1"], "query_set": "inline_acl"}]

    def iter_corpus_clean(self):
        return iter([])


class _DummyEmbedding(SpecterModelEmbeddingPort):
    def get_embedding_dimension(self) -> int:
        return 768

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vec = [0.0] * 768
        vec[0] = 1.0
        return [list(vec) for _ in texts]

    def embed_query(self, query: str) -> list[float]:
        vec = [0.0] * 768
        vec[0] = 1.0
        return vec


class _InMemoryParquetLake(ParquetDataLakeStoragePort):
    def __init__(self) -> None:
        self.stored: dict[str, bytes] = {}

    def parquet_exists(self, bucket: str, key: str) -> bool:
        return key in self.stored

    def store_parquet(self, bucket: str, key: str, parquet_bytes: bytes) -> str:
        self.stored[key] = parquet_bytes
        return f"{bucket}/{key}"

    def read_parquet(self, bucket: str, key: str) -> bytes:
        return self.stored.get(key, b"")

    def delete_parquet(self, bucket: str, key: str) -> bool:
        return self.stored.pop(key, None) is not None


class _InMemoryVectorRepo(PaperVectorRepositoryPort, MultiVectorPaperRetrieverPort):
    def __init__(self, preseeded: list[str] | None = None) -> None:
        self.rows: dict[str, PaperVectorRecord] = {}
        for pid in preseeded or []:
            self.rows[pid] = MagicMock(arxiv_id=pid)

    def list_existing_arxiv_ids(self) -> set[str]:
        return set(self.rows.keys())

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        self.rows[record.arxiv_id] = record

    def save_paper_vectors_batch(self, records: list[PaperVectorRecord]) -> int:
        for r in records:
            self.rows[r.arxiv_id] = r
        return len(records)

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        return arxiv_id in self.rows

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        return self.rows.get(arxiv_id)

    def search_similar_papers(self, query_vector: list[float], limit: int = 10) -> list[dict[str, Any]]:
        return []

    def search_similar_chunks(self, query_vector: list[float], limit: int = 10) -> list[dict[str, Any]]:
        return []

    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 50
    ) -> list[MultiVectorSearchCandidate]:
        return [
            MultiVectorSearchCandidate(
                arxiv_id=pid,
                title=f"Title {pid}",
                primary_category="cs.AI",
                abstract_text="Example abstract text for retrieval verification.",
                dense_abstract_distance=0.05 + (i * 0.01),
            )
            for i, pid in enumerate(sorted(self.rows.keys())[:limit])
        ]

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 50
    ) -> list[MultiVectorSearchCandidate]:
        return []

    def search_by_text_bm25(
        self, query_text: str, limit: int = 50
    ) -> list[MultiVectorSearchCandidate]:
        return []


class _IdentityReranker(CrossEncoderRerankerPort):
    def score_pairs(self, query: str, candidate_texts: list[str]) -> list[float]:
        return [1.0 for _ in candidate_texts]


class _FakeArxivApi:
    def check_connectivity(self) -> dict[str, Any]:
        return {"source": "arxiv", "status": "OK"}

    def discover_by_category(self, category: str, max_results: int, start: int = 0) -> list[PaperMetadata]:
        return []

    def discover_by_category_window(
        self,
        category: str,
        start_date: str,
        end_date: str,
        max_results: int = 200,
        start: int = 0,
    ) -> list[PaperMetadata]:
        if start > 0:
            return []
        return [
            PaperMetadata(
                arxiv_id=f"{category.replace('.', '')}_existing",
                title="Already Existing Paper",
                abstract="X" * 120,
                primary_category=category,
                all_categories=[category],
            ),
            PaperMetadata(
                arxiv_id=f"{category.replace('.', '')}_new_1",
                title="Novel Retrieval Study",
                abstract="A comprehensive abstract studying neural vector indexing at hundred-thousand document scale. " * 2,
                primary_category=category,
                all_categories=[category],
            ),
            PaperMetadata(
                arxiv_id=f"{category.replace('.', '')}_new_2",
                title="Another Empirical Paper",
                abstract="Detailed mathematical and experimental analysis of distributed Parquet pipelines over clusters. " * 2,
                primary_category=category,
                all_categories=[category],
            ),
        ]

    def fetch_metadata_batch(self, arxiv_ids: list[str]) -> dict[str, PaperMetadata]:
        return {}


class _FakeReadinessProber(PipelineStageReadinessProberPort):
    def probe_all_stages(self) -> PipelineReadinessReport:
        stages = [
            PipelineStageProbeResult(stage_id="arxiv_api", target_host="export.arxiv.org", target_port=443, status="UP"),
            PipelineStageProbeResult(stage_id="minio", target_host="100.124.35.38", target_port=9000, status="UP"),
            PipelineStageProbeResult(stage_id="pgvector", target_host="100.124.35.38", target_port=6432, status="UP"),
            PipelineStageProbeResult(stage_id="specter2", target_host="100.110.42.27", target_port=9555, status="UP"),
        ]
        return PipelineReadinessReport(is_ready=True, stages=stages, checked_at_utc="2026-11-29T16:00:00Z")


class _FakeVmDiskProbe(VmDiskCapacityProbePort):
    def __init__(self, free_gb: float, swap_mb: int = 2048) -> None:
        self._free_bytes = int(free_gb * (1024**3))
        self._swap_mb = swap_mb

    def probe_disk_and_swap(self) -> VmDiskCapacitySnapshot:
        return VmDiskCapacitySnapshot(
            host="100.124.35.38",
            mount_point="/",
            total_bytes=32 * (1024**3),
            used_bytes=12 * (1024**3),
            free_bytes=self._free_bytes,
            swap_total_mb=self._swap_mb,
            swap_free_mb=self._swap_mb,
        )


class TestArxiv100kScalePipeline(unittest.TestCase):
    def test_quarterly_window_builder_spans_descending(self) -> None:
        windows = build_arxiv_quarterly_windows(start_year=2026, end_year=2025)
        self.assertEqual(len(windows), 8)
        self.assertEqual(windows[0], ("202610010000", "202612312359"))
        self.assertEqual(windows[-1], ("202501010000", "202503312359"))

    def test_atom_structuring_serializes_valid_parquet(self) -> None:
        service = ArxivAtomMetadataStructuringService()
        serializer = PyArrowHierarchicalParquetSerializer()
        paper = PaperMetadata(
            arxiv_id="2611.99999v1",
            title="Scalable Neural Search",
            abstract="This work evaluates vector indexing at 100k scale using SPECTER2 and pgvector.",
            authors=["Ada Lovelace"],
            primary_category="cs.IR",
            all_categories=["cs.IR", "cs.LG"],
            published="2026-11-28T00:00:00Z",
            url="https://arxiv.org/abs/2611.99999v1",
        )
        doc, clean_abs = service.build_structured_document(paper)
        self.assertIn("SPECTER2", clean_abs)
        pq_bytes = serializer.serialize_document(doc)
        self.assertGreater(len(pq_bytes), 500)

    def test_arxiv_client_window_query_and_429_backoff(self) -> None:
        client = ArxivApiClient(arxiv_sleep_seconds=0.0, metadata_max_retries=2, metadata_backoff_base=0)
        resp_429 = MagicMock(status_code=429)
        resp_ok = MagicMock(
            status_code=200,
            text="""<?xml version="1.0" encoding="UTF-8"?>
            <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
              <entry>
                <id>http://arxiv.org/abs/2611.00001v1</id>
                <title>Test Paper</title>
                <summary>Detailed summary text exceeding minimum length checks easily.</summary>
                <published>2026-11-28T00:00:00Z</published>
                <arxiv:primary_category term="cs.AI"/>
                <category term="cs.AI"/>
              </entry>
            </feed>""",
        )
        with patch("src.infrastructure.adapters.arxiv_atom_api_http_client.requests.get", side_effect=[resp_429, resp_ok]) as mock_get:
            papers = client.discover_by_category_window("cs.AI", "202610010000", "202612312359", max_results=200, start=0)
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0].arxiv_id, "2611.00001v1")
        sent_query = mock_get.call_args.kwargs["params"]["search_query"]
        self.assertEqual(sent_query, "cat:cs.AI AND submittedDate:[202610010000 TO 202612312359]")

    def test_minio_s3_telemetry_caches_clock_offset_across_pages(self) -> None:
        adapter = MinioS3StorageTelemetryAdapter()
        page1 = b"""<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
            <IsTruncated>true</IsTruncated>
            <Contents><Key>a.parquet</Key><Size>100</Size><LastModified>2026-11-29T10:00:00Z</LastModified></Contents>
        </ListBucketResult>"""
        page2 = b"""<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
            <IsTruncated>false</IsTruncated>
            <Contents><Key>b.parquet</Key><Size>250</Size><LastModified>2026-11-29T11:00:00Z</LastModified></Contents>
        </ListBucketResult>"""
        with (
            patch.object(adapter, "_fetch_server_clock_offset", return_value=MagicMock()) as mock_clock,
            patch.object(adapter, "_execute_s3_get", side_effect=[page1, page2]),
        ):
            res = adapter.get_bucket_telemetry("arxiv-parquet-lake")
        self.assertEqual(mock_clock.call_count, 1)
        self.assertEqual(res["object_count"], 2)
        self.assertEqual(res["bytes"], 350)

    def test_preflight_blocks_low_disk_and_passes_after_expansion(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = _InMemoryVectorRepo(preseeded=["csAI_existing"])
            lake = _InMemoryParquetLake()
            emb = _DummyEmbedding()
            handler = MultiVectorSearchHandler(
                embedding_port=emb,
                retriever_port=repo,
                cross_encoder_port=_IdentityReranker(),
                rrf_service=WeightedReciprocalRankFusionService(0.6, 0.4, 60),
                quota_policy=SearchCandidateQuotaPolicy(),
                text_builder=PaperRepresentativeTextBuilder(),
                min_similarity_score=0.50,
            )
            serializer = PyArrowHierarchicalParquetSerializer()
            lit_uc = RunLitSearchBenchmarkUseCase(
                dataset_port=_DummyLitSearchDataset(),
                embedding_port=emb,
                vector_repo=repo,
                parquet_lake=lake,
                parquet_serializer=serializer,
                search_handler=handler,
                benchmark_dir=Path(tmpdir) / "LitSearch",
            )
            uc_blocked = RunArxiv100kScaleUseCase(
                litsearch_use_case=lit_uc,
                arxiv_api=_FakeArxivApi(),
                embedding_port=emb,
                vector_repo=repo,
                parquet_lake=lake,
                parquet_serializer=serializer,
                search_handler=handler,
                readiness_prober=_FakeReadinessProber(),
                vm_disk_probe=_FakeVmDiskProbe(free_gb=4.0, swap_mb=0),
                arxiv_100k_dir=Path(tmpdir) / "ArXiv100k",
                litsearch_dir=Path(tmpdir) / "LitSearch",
            )
            pre = uc_blocked.run_preflight()
            self.assertFalse(pre.passed)
            with self.assertRaises(RuntimeError):
                uc_blocked.execute(stage="arxiv-atom", target_total=3)

            uc_ready = RunArxiv100kScaleUseCase(
                litsearch_use_case=lit_uc,
                arxiv_api=_FakeArxivApi(),
                embedding_port=emb,
                vector_repo=repo,
                parquet_lake=lake,
                parquet_serializer=serializer,
                search_handler=handler,
                readiness_prober=_FakeReadinessProber(),
                vm_disk_probe=_FakeVmDiskProbe(free_gb=18.5, swap_mb=2048),
                arxiv_100k_dir=Path(tmpdir) / "ArXiv100k",
                litsearch_dir=Path(tmpdir) / "LitSearch",
                categories=("cs.AI",),
            )
            res = uc_ready.execute(stage="arxiv-atom", target_total=3)
            self.assertTrue(res["preflight"].passed)
            self.assertEqual(res["arxiv_atom_ingestion"]["final_total_indexed"], 3)
            self.assertIn("category=cs.AI/csAI_new_1.parquet", lake.stored)

            golden_path = uc_ready.scaffold_manual_golden_template(template_count=5)
            golden_rows = json.loads(golden_path.read_text(encoding="utf-8"))
            self.assertEqual(len(golden_rows), 5)
            golden_rows[0]["query"] = "neural vector indexing"
            golden_rows[0]["paper_id"] = ["csAI_new_1"]
            golden_path.write_text(json.dumps(golden_rows), encoding="utf-8")

            custom_report = uc_ready.evaluate_custom_golden()
            self.assertIsNotNone(custom_report)
            assert custom_report is not None
            self.assertEqual(custom_report["golden_queries_total"], 1)
            self.assertGreaterEqual(custom_report["retrieval"]["recall_at_k"]["recall@5"], 1.0)


if __name__ == "__main__":
    unittest.main()
