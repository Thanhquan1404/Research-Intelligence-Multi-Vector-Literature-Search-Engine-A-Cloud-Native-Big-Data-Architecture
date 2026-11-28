"""Unit tests for ArxivPaperVectorizationStation."""

from __future__ import annotations

import unittest
from typing import Any

from src.application.stations.arxiv_paper_vectorization_station import (
    ArxivPaperVectorizationStation,
)
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.paper_lake_reader_port import PaperLakeReaderPort
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.parquet_data_lake_storage_port import NullParquetDataLakeStorage
from src.domain.ports.rejected_paper_registry_port import NullRejectedPaperRegistry
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.ports.transient_blob_storage_port import NullTransientBlobStorage


VALID_ACADEMIC_ABSTRACT = (
    "This research paper introduces a novel deep representation learning mechanism for complex "
    "neural network architectures. We evaluate the proposed methodological approach on extensive "
    "standard academic benchmark datasets and demonstrate statistically significant improvements "
    "over previous state of the art baselines. Furthermore, our theoretical analysis provides "
    "rigorous convergence guarantees under non-convex stochastic gradient optimization conditions, "
    "establishing robust empirical bounds that hold reliably across diverse application domains, "
    "different computational workloads, and multi-modal scientific evaluation protocols."
)

VALID_ACADEMIC_METHODS = (
    "We formulate the mathematical objective function using contrastive information bounds. "
    "The stochastic optimizer iteratively updates model parameters over randomized mini-batches "
    "sampled from the empirical training distribution. To ensure algorithmic stability, gradient "
    "vectors are adaptively scaled according to running exponential moments. We formalize "
    "the structural regularizer as an invariant metric over latent manifold representations, "
    "guaranteeing numerical convergence and preventing catastrophic representational drift "
    "throughout the distributed training lifecycle across cluster nodes."
)


class MockLakeReader(PaperLakeReaderPort):
    def __init__(self, records: list[dict[str, Any]] | None = None) -> None:
        self.records = records or [
            {
                "native_id": "2405.0001",
                "title": "A Novel Method for Representation Learning",
                "primary_category": "cs.AI",
                "front_matter": {
                    "abstract": VALID_ACADEMIC_ABSTRACT,
                },
                "body": [
                    {
                        "heading": "3. Methodology",
                        "imrad_role": "methods",
                        "text": VALID_ACADEMIC_METHODS,
                    }
                ],
            }
        ]

    def read_paper_records(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.records


class MockEmbeddingModel(SpecterModelEmbeddingPort):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # Deterministic 4-dimensional mock vector
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    def get_embedding_dimension(self) -> int:
        return 4


class MockVectorRepo(PaperVectorRepositoryPort):
    def __init__(self) -> None:
        self.saved: list[PaperVectorRecord] = []

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        self.saved.append(record)

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        return any(r.arxiv_id == arxiv_id for r in self.saved)

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        for r in self.saved:
            if r.arxiv_id == arxiv_id:
                return r
        return None

    def search_similar_papers(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []

    def search_similar_chunks(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []


class TestVectorizationStation(unittest.TestCase):
    def test_station_executes_and_saves_vector_record(self) -> None:
        reader = MockLakeReader()
        model = MockEmbeddingModel()
        repo = MockVectorRepo()

        station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=model,
            vector_repo=repo,
        )

        res = station.execute()
        self.assertEqual(res.status, "OK")
        self.assertEqual(res.details["papers_vectorized"], 1)
        self.assertEqual(len(repo.saved), 1)

        saved_record = repo.saved[0]
        self.assertEqual(saved_record.arxiv_id, "2405.0001")
        self.assertEqual(len(saved_record.paper_vector), 4)
        self.assertIsNotNone(saved_record.method_vector)

    def test_station_fallback_when_methods_fail_quality_gate(self) -> None:
        reader = MockLakeReader(
            records=[
                {
                    "native_id": "2405.0002",
                    "title": "Short Method Paper",
                    "primary_category": "cs.AI",
                    "front_matter": {
                        "abstract": VALID_ACADEMIC_ABSTRACT,
                    },
                    "body": [
                        {
                            "heading": "3. Methodology",
                            "imrad_role": "methods",
                            "text": "Short method description.",
                        }
                    ],
                }
            ]
        )
        model = MockEmbeddingModel()
        repo = MockVectorRepo()

        station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=model,
            vector_repo=repo,
        )

        res = station.execute()
        self.assertEqual(res.status, "OK")
        self.assertEqual(res.details["papers_vectorized"], 1)
        self.assertEqual(len(repo.saved), 1)

        saved_record = repo.saved[0]
        self.assertEqual(saved_record.arxiv_id, "2405.0002")
        self.assertIsNone(saved_record.method_vector)
        self.assertEqual(saved_record.paper_vector, saved_record.abstract_vector)

    def test_station_skips_paper_when_abstract_fails_quality_gate(self) -> None:
        reader = MockLakeReader(
            records=[
                {
                    "native_id": "2405.0003",
                    "title": "Short Abstract Paper",
                    "primary_category": "cs.AI",
                    "front_matter": {
                        "abstract": "Too short abstract.",
                    },
                    "body": [
                        {
                            "heading": "3. Methodology",
                            "imrad_role": "methods",
                            "text": VALID_ACADEMIC_METHODS,
                        }
                    ],
                }
            ]
        )
        model = MockEmbeddingModel()
        repo = MockVectorRepo()

        station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=model,
            vector_repo=repo,
        )

        res = station.execute()
        self.assertEqual(res.status, "WARNING")
        self.assertEqual(res.details["papers_vectorized"], 0)
        self.assertEqual(res.details["papers_skipped"], 1)
        self.assertEqual(len(repo.saved), 0)

    def test_station_skips_already_embedded_unless_force_reembed(self) -> None:
        reader = MockLakeReader()
        model = MockEmbeddingModel()
        repo = MockVectorRepo()

        station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=model,
            vector_repo=repo,
            force_reembed=False,
        )
        first = station.execute()
        self.assertEqual(first.details["papers_vectorized"], 1)

        second = station.execute()
        self.assertEqual(second.details["papers_vectorized"], 0)
        self.assertEqual(second.details["papers_skipped"], 1)

        reembed_station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=model,
            vector_repo=repo,
            force_reembed=True,
        )
        third = reembed_station.execute()
        self.assertEqual(third.details["papers_vectorized"], 1)
        self.assertEqual(len(repo.saved), 2)

    def test_station_rolls_back_raw_and_parquet_when_unembeddable(self) -> None:
        lake_key = "category=cs.AI/2405.0099.parquet"
        reader = MockLakeReader(
            records=[
                {
                    "native_id": "2405.0099",
                    "title": "Unembeddable Abstract Paper",
                    "primary_category": "cs.AI",
                    "_lake_object_key": lake_key,
                    "front_matter": {"abstract": "Too short"},
                    "body": [],
                }
            ]
        )
        blob = NullTransientBlobStorage()
        blob.put_blob("raw-arxiv-pdfs", "raw/2405.0099.pdf", b"%PDF-1.4\n")
        parquet = NullParquetDataLakeStorage()
        parquet.store_parquet("arxiv-parquet-lake", lake_key, b"PAR1badPAR1")
        rejected = NullRejectedPaperRegistry()

        station = ArxivPaperVectorizationStation(
            lake_reader=reader,
            embedding_model=MockEmbeddingModel(),
            vector_repo=MockVectorRepo(),
            blob_storage=blob,
            parquet_lake=parquet,
            rejected_registry=rejected,
        )
        res = station.execute()
        self.assertEqual(res.details["papers_vectorized"], 0)
        self.assertEqual(res.details["papers_rolled_back"], 1)
        self.assertFalse(blob.blob_exists("raw-arxiv-pdfs", "raw/2405.0099.pdf"))
        self.assertFalse(parquet.parquet_exists("arxiv-parquet-lake", lake_key))
        self.assertTrue(rejected.is_rejected("2405.0099"))


if __name__ == "__main__":
    unittest.main()
