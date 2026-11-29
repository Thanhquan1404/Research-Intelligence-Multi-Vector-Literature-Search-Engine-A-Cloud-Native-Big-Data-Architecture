"""Checkpoint unit & offline integration tests for Priority 1 LitSearch benchmark components."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Iterator

from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.application.use_cases.run_litsearch_benchmark_use_case import (
    RunLitSearchBenchmarkUseCase,
)
from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort
from src.domain.ports.litsearch_dataset_port import LitSearchDatasetPort
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.parquet_data_lake_storage_port import NullParquetDataLakeStorage
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.services.litsearch_text_structuring_service import (
    LitSearchTextStructuringService,
)
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.retrieval_recall_metrics_calculator import (
    RetrievalRecallMetricsCalculator,
)
from src.domain.services.search_candidate_quota_policy import SearchCandidateQuotaPolicy
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)
from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)


class _FakeLitSearchDataset(LitSearchDatasetPort):
    def load_queries(self) -> list[dict[str, Any]]:
        return [
            {
                "query_id": 0,
                "query": "knowledge distillation for language model compression",
                "paper_id": ["202719327"],
                "query_set": "inline_acl",
                "specificity": 0,
                "quality": 2,
            },
            {
                "query_id": 1,
                "query": "hallucination detection in neural sequence generation",
                "paper_id": ["226254579", "204976362"],
                "query_set": "author",
                "specificity": 1,
                "quality": 2,
            },
        ]

    def iter_corpus_clean(self) -> Iterator[dict[str, Any]]:
        yield {
            "paper_id": "202719327",
            "title": "DistilBERT: Task-Agnostic Knowledge Distillation",
            "abstract": "We propose a method to pre-train a smaller general-purpose language representation model via knowledge distillation.",
            "citations": [111, 222],
            "full_paper": "1. Introduction\nPretraining large transformers is expensive.\n\n2. Methodology\nWe distill teacher logits with cosine loss across transformer layers during pretraining.",
        }
        yield {
            "paper_id": "226254579",
            "title": "Token-Level Hallucination Detection in Neural Sequence Generation",
            "abstract": "Post-hoc token and sentence hallucination detection framework using contextual consistency metrics across neural generation models.",
            "citations": [333],
            "full_paper": "1. Introduction\nNeural sequence generators hallucinate facts.\n\n2. Methods\nWe score token confidence using bidirectional grounding classifiers.",
        }
        yield {
            "paper_id": "999000111",
            "title": "Distractor Paper on Graph Convolutions",
            "abstract": "A spectral graph convolutional network architecture for molecular property prediction benchmarks.",
            "citations": [],
            "full_paper": "1. Introduction\nGraphs encode molecular topology cleanly.",
        }
        yield {
            "paper_id": "204976362",
            "title": "Sentence-Level Hallucination Verification",
            "abstract": "Evaluating factual consistency at the sentence level for neural abstractive summarization systems.",
            "citations": [],
            "full_paper": "1. Introduction\nHallucination affects abstractive summaries.",
        }


class _FakeEmbedder(SpecterModelEmbeddingPort):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vecs: list[list[float]] = []
        for idx, _ in enumerate(texts):
            v = [0.0] * 8
            v[idx % 8] = 1.0
            vecs.append(v)
        return vecs

    def get_embedding_dimension(self) -> int:
        return 8


class _InMemoryVectorRepoAndRetriever(PaperVectorRepositoryPort, MultiVectorPaperRetrieverPort):
    def __init__(self) -> None:
        self.rows: dict[str, PaperVectorRecord] = {}

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        self.rows[record.arxiv_id] = record

    def save_paper_vectors_batch(self, records: list[PaperVectorRecord]) -> int:
        for r in records:
            self.rows[r.arxiv_id] = r
        return len(records)

    def list_existing_arxiv_ids(self) -> set[str]:
        return set(self.rows.keys())

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        return arxiv_id in self.rows

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        return self.rows.get(arxiv_id)

    def search_similar_papers(self, query_vector: list[float], limit: int = 10) -> list[dict[str, Any]]:
        return []

    def search_similar_chunks(self, query_vector: list[float], limit: int = 10) -> list[dict[str, Any]]:
        return []

    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        out: list[MultiVectorSearchCandidate] = []
        for i, rec in enumerate(self.rows.values()):
            out.append(
                MultiVectorSearchCandidate(
                    arxiv_id=rec.arxiv_id,
                    title=rec.title,
                    abstract_text=rec.abstract_text,
                    primary_category=rec.primary_category,
                    dense_abstract_distance=0.05 + (i * 0.02),
                )
            )
        return out[:limit]

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        return []

    def search_by_text_bm25(
        self, query_text: str, limit: int = 10
    ) -> list[MultiVectorSearchCandidate]:
        return []


class _FakeCrossEncoder(CrossEncoderRerankerPort):
    def score_pairs(self, query: str, candidate_texts: list[str]) -> list[float]:
        return [1.0 for _ in candidate_texts]


class LitSearchBenchmarkTests(unittest.TestCase):
    def test_structuring_and_parquet_roundtrip(self) -> None:
        svc = LitSearchTextStructuringService()
        doc, clean_abs, clean_meth = svc.build_structured_document(
            paper_id="202719327",
            title="DistilBERT",
            abstract="Pre-training compressed transformers via knowledge distillation.",
            full_paper="1. Introduction\nIntro paragraph long enough to pass the section character threshold for chunking and Parquet serialization cleanly.\n\n2. Methodology\nMethod paragraph describing masked language model distillation loss and cosine similarity alignment.",
            citations=[12, 34],
        )
        self.assertEqual(doc["arxiv_id"], "202719327")
        self.assertEqual(doc["primary_category"], "LitSearch")
        self.assertIn("knowledge distillation", clean_abs)
        self.assertIn("distillation loss", clean_meth)

        serializer = PyArrowHierarchicalParquetSerializer()
        pq_bytes = serializer.serialize_document(doc)
        restored = serializer.deserialize_document(pq_bytes)
        self.assertEqual(restored["arxiv_id"], "202719327")
        self.assertGreaterEqual(len(restored["sections"]), 2)

    def test_recall_metrics_calculator(self) -> None:
        calc = RetrievalRecallMetricsCalculator()
        q0 = calc.evaluate_query(
            retrieved_ids=["10", "20", "30", "40", "50", "60"],
            gold_ids=["20", "99"],
        )
        self.assertEqual(q0["recall_at_k"]["recall@5"], 0.5)
        self.assertEqual(q0["hit_at_k"]["hit@5"], 1.0)
        self.assertEqual(q0["rr_at_10"], 0.5)

        agg = calc.aggregate_results(
            [
                {
                    "query_set": "inline_acl",
                    **q0,
                    "timings_ms": {"total_ms": 120.0},
                }
            ]
        )
        self.assertEqual(agg["queries_evaluated"], 1)
        self.assertEqual(agg["recall_at_k"]["recall@100"], 0.5)
        self.assertEqual(agg["latency_ms"]["total_ms"]["p50_ms"], 120.0)

    def test_use_case_end_to_end_golden_ingest_and_evaluate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _InMemoryVectorRepoAndRetriever()
            lake = NullParquetDataLakeStorage()
            search_handler = MultiVectorSearchHandler(
                embedding_port=_FakeEmbedder(),
                retriever_port=repo,
                cross_encoder_port=_FakeCrossEncoder(),
                rrf_service=WeightedReciprocalRankFusionService(0.6, 0.4, 60),
                quota_policy=SearchCandidateQuotaPolicy(),
                text_builder=PaperRepresentativeTextBuilder(),
                min_similarity_score=0.50,
            )
            uc = RunLitSearchBenchmarkUseCase(
                dataset_port=_FakeLitSearchDataset(),
                embedding_port=_FakeEmbedder(),
                vector_repo=repo,
                parquet_lake=lake,
                parquet_serializer=PyArrowHierarchicalParquetSerializer(),
                search_handler=search_handler,
                benchmark_dir=Path(tmp) / "LitSearch",
                batch_size=2,
                upload_workers=2,
            )
            report = uc.execute(stage="all", max_papers=3)
            self.assertTrue(uc.golden_dataset_path.exists())
            self.assertTrue(uc.evaluation_report_path.exists())

            golden = json.loads(uc.golden_dataset_path.read_text(encoding="utf-8"))
            self.assertEqual(len(golden), 2)
            self.assertEqual(golden[0]["paper_id"], ["202719327"])

            # All 3 gold papers prioritized over distractor when max_papers=3 -> gold_ids_covered=3
            self.assertEqual(report["ingestion"]["gold_ids_covered"], 3)
            self.assertEqual(len(repo.rows), 3)
            self.assertTrue(lake.parquet_exists("arxiv-parquet-lake", "category=LitSearch/202719327.parquet"))
            # Verify resumability: second run with higher max_papers keeps existing 3 & adds 1 distractor
            resumed = uc.ingest_corpus_subset(queries=golden, max_papers=4)
            self.assertEqual(resumed["ingested_new_papers"], 1)
            self.assertEqual(len(repo.rows), 4)
            self.assertEqual(report["retrieval"]["recall_at_k"]["recall@5"], 1.0)
            self.assertEqual(report["retrieval"]["recall_at_k"]["recall@100"], 1.0)


if __name__ == "__main__":
    unittest.main()
