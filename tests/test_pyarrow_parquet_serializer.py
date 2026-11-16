"""Unit tests for PyArrow hierarchical paper Parquet serialization."""

from __future__ import annotations

import json
import unittest

from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)


class TestPyArrowParquetSerializer(unittest.TestCase):
    """Test schema compliance, Snappy compression, and round-trip deserialization."""

    def setUp(self) -> None:
        self.serializer = PyArrowHierarchicalParquetSerializer(compression="snappy")
        self.sample_doc = {
            "schema_version": "0.3.2",
            "document_id": "arxiv:2405.01234v1",
            "native_id": "2405.01234",
            "front_matter": {
                "title": "Scalable Neural Representations for Sparse Graph Reasoning",
                "arxiv_id": "2405.01234",
                "abstract": {"knowledge": "We propose a novel framework for scalable graph reasoning... " * 30},
                "authors": [{"name": "Alice Walker"}, {"name": "Bob Smith"}],
                "primary_category": "cs.AI",
                "all_categories": ["cs.AI", "cs.LG"],
                "published_date": "2024-05-02T14:32:00Z",
                "doi": "10.1234/arxiv.2405.01234",
                "journal_ref": "Nature AI 2024",
            },
            "body": [
                {
                    "heading": "1. Introduction",
                    "level": 1,
                    "imrad_role": "introduction",
                    "char_count": 25000,
                    "content_sha1": "a1b2c3d4",
                    "text": "Deep neural networks have achieved remarkable breakthroughs in representation learning. " * 300,
                    "children": [
                        {
                            "heading": "1.1 Prior Work",
                            "level": 2,
                            "imrad_role": "introduction",
                            "char_count": 12000,
                            "content_sha1": "e5f6g7h8",
                            "text": "Previous literature focused on dense message passing algorithms on full graphs. " * 200,
                            "children": [],
                        }
                    ],
                },
                {
                    "heading": "2. Methodology",
                    "level": 1,
                    "imrad_role": "methods",
                    "char_count": 35000,
                    "content_sha1": "i9j0k1l2",
                    "text": "Let G = (V, E) be a sparse graph with node feature matrix X and adjacency matrix A. " * 400,
                    "children": [],
                },
                {
                    "heading": "3. Experiments",
                    "level": 1,
                    "imrad_role": "results",
                    "char_count": 30000,
                    "content_sha1": "m3n4o5p6",
                    "text": "We evaluate on benchmark datasets including OGB and Reddit graph datasets. " * 350,
                    "children": [],
                },
            ],
            "quality_gate": {
                "status": "accepted",
                "validation_reasons": [],
                "metrics": {
                    "total_chars": 102000,
                    "body_sections": 4,
                },
            },
        }

    def test_serialize_and_compression(self) -> None:
        parquet_bytes = self.serializer.serialize_document(self.sample_doc)
        self.assertIsInstance(parquet_bytes, bytes)
        self.assertGreater(len(parquet_bytes), 0)

        # Verify Parquet magic bytes: 'PAR1' at start and end
        self.assertTrue(parquet_bytes.startswith(b"PAR1"))
        self.assertTrue(parquet_bytes.endswith(b"PAR1"))

        # Compare with JSON size to verify compression efficiency
        json_bytes = json.dumps(self.sample_doc).encode("utf-8")
        compression_ratio = len(parquet_bytes) / len(json_bytes)
        # Slashes storage by >50% (often >80% on full paper text)
        self.assertLess(compression_ratio, 0.50, f"Expected >50% compression, got ratio {compression_ratio:.2f}")

    def test_roundtrip_deserialization(self) -> None:
        parquet_bytes = self.serializer.serialize_document(self.sample_doc)
        deserialized = self.serializer.deserialize_document(parquet_bytes)

        self.assertEqual(deserialized["arxiv_id"], "2405.01234")
        self.assertEqual(deserialized["primary_category"], "cs.AI")
        self.assertEqual(deserialized["quality_gate_status"], "accepted")
        self.assertEqual(len(deserialized["authors"]), 2)
        self.assertEqual(deserialized["authors"][0], "Alice Walker")

        # Verify flattened sections: should contain root + child + second + third = 4 sections
        sections = deserialized["sections"]
        self.assertEqual(len(sections), 4)
        self.assertEqual(sections[0]["heading"], "1. Introduction")
        self.assertEqual(sections[0]["imrad_role"], "introduction")
        self.assertEqual(sections[1]["heading"], "1.1 Prior Work")
        self.assertEqual(sections[1]["level"], 2)
        self.assertEqual(sections[2]["heading"], "2. Methodology")
        self.assertEqual(sections[2]["imrad_role"], "methods")
        self.assertEqual(sections[3]["heading"], "3. Experiments")
        self.assertEqual(sections[3]["imrad_role"], "results")


if __name__ == "__main__":
    unittest.main()
