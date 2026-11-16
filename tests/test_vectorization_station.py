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
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort


class MockLakeReader(PaperLakeReaderPort):
    def read_paper_records(self, limit: int | None = None) -> list[dict[str, Any]]:
        return [
            {
                "native_id": "2405.0001",
                "title": "A Novel Method for Representation Learning",
                "primary_category": "cs.AI",
                "front_matter": {
                    "abstract": "This paper introduces a novel learning mechanism.",
                },
                "body": [
                    {
                        "heading": "3. Methodology",
                        "imrad_role": "methods",
                        "text": "We formulate the objective function using contrastive bounds. "
                        "The optimizer updates parameters over mini-batches.",
                    }
                ],
            }
        ]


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


if __name__ == "__main__":
    unittest.main()
