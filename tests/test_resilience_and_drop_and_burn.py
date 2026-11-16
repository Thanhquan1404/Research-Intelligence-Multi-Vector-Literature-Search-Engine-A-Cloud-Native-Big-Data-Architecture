"""Unit tests for pipeline resilience, 50MB size gating, and Drop-and-Burn lifecycle."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)
from src.application.stations.arxiv_paper_structuring_station import (
    ArxivPaperStructuringStation,
)
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.ports.dead_letter_queue_port import DeadLetterQueuePort
from src.domain.ports.parquet_data_lake_storage_port import (
    ParquetDataLakeStoragePort,
)
from src.domain.ports.streaming_event_producer_port import (
    StreamingEventProducerPort,
)
from src.domain.ports.transient_blob_storage_port import (
    TransientBlobStoragePort,
)
from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)


class MockBlobStorage(TransientBlobStoragePort):
    def __init__(self) -> None:
        self.blobs: dict[tuple[str, str], bytes] = {}
        self.burned_keys: list[str] = []

    def put_blob(self, bucket: str, key: str, data: bytes) -> str:
        self.blobs[(bucket, key)] = data
        return f"{bucket}/{key}"

    def get_blob_bytes(self, bucket: str, key: str) -> bytes:
        return self.blobs.get((bucket, key), b"")

    def burn_blob(self, bucket: str, key: str) -> bool:
        self.burned_keys.append(f"{bucket}/{key}")
        return self.blobs.pop((bucket, key), None) is not None

    def blob_exists(self, bucket: str, key: str) -> bool:
        return (bucket, key) in self.blobs


class MockParquetLake(ParquetDataLakeStoragePort):
    def __init__(self) -> None:
        self.tables: dict[tuple[str, str], bytes] = {}

    def store_parquet(self, bucket: str, key: str, parquet_bytes: bytes) -> str:
        self.tables[(bucket, key)] = parquet_bytes
        return f"{bucket}/{key}"

    def read_parquet(self, bucket: str, key: str) -> bytes:
        return self.tables.get((bucket, key), b"")

    def parquet_exists(self, bucket: str, key: str) -> bool:
        return (bucket, key) in self.tables


class MockProducer(StreamingEventProducerPort):
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def publish(self, topic: str, key: str, event_type: str, payload: dict[str, Any]) -> None:
        self.events.append({"topic": topic, "key": key, "event_type": event_type, "payload": payload})

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass


class MockDLQ(DeadLetterQueuePort):
    def __init__(self) -> None:
        self.failures: list[dict[str, Any]] = []

    def route_failure(
        self,
        native_id: str,
        stage: str,
        error_type: str,
        error_message: str,
        failed_payload: dict[str, Any],
        traceback_str: str = "",
        retry_count: int = 0,
        elapsed_seconds: float = 0.0,
        byte_size: int = 0,
        raw_pdf_burned: bool = False,
    ) -> Any:
        record = {
            "native_id": native_id,
            "stage": stage,
            "error_type": error_type,
            "error_message": error_message,
            "payload": failed_payload,
            "byte_size": byte_size,
            "raw_pdf_burned": raw_pdf_burned,
        }
        self.failures.append(record)
        return record


class MockExtractor:
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    def extract_sections(self, pdf_path: Path) -> tuple[list[Section], str]:
        if self.should_fail:
            raise RuntimeError("Corrupted xref table or unreadable font encoding")
        sec1 = Section(heading="1. Introduction", content="Deep learning text " * 100, level=1)
        sec2 = Section(heading="2. Methodology", content="Proposed method formulation " * 100, level=1)
        sec3 = Section(heading="3. Experimental Results", content="Evaluation benchmarks " * 100, level=1)
        sec4 = Section(heading="4. Conclusion", content="Final summary and remarks " * 100, level=1)
        all_text = " ".join([sec1.content, sec2.content, sec3.content, sec4.content])
        return [sec1, sec2, sec3, sec4], all_text


class MockRepo:
    def __init__(self) -> None:
        self.saved_output: dict[str, Any] = {}
        self.access_log: list[Any] = []
        self.discovered: list[Any] = []

    def save_paper_output(self, aid: str, doc: Any, gate: Any) -> None:
        self.saved_output[aid] = (doc, gate)

    def find_raw_pdf(self, aid: str, raw_path: str = "") -> Path | None:
        return None

    def load_discovered_papers(self) -> list[Any]:
        return self.discovered

    def save_discovered_papers(self, papers: list[Any]) -> None:
        self.discovered = papers

    def save_access_log(self, records: list[Any]) -> None:
        self.access_log = records

    def save_batch_summary(self, summary: Any, results: Any) -> None:
        pass


class MockDownloader:
    def __init__(self, bytes_size: int = 1000, error: str | None = None) -> None:
        self.bytes_size = bytes_size
        self.error = error

    def download_pdf(self, arxiv_id: str, url: str, force: bool = False) -> IngestRecord:
        tf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tf.write(b"%PDF-1.4 mock content" * 10)
        tf.close()
        return IngestRecord(
            native_id=arxiv_id,
            document_url=url,
            status=200 if not self.error else None,
            bytes_size=self.bytes_size,
            raw_path=tf.name,
            error=self.error,
        )


class TestResilienceAndDropAndBurn(unittest.TestCase):
    """Test suite for resilience boundaries, size limits, and Drop-and-Burn guarantees."""

    def test_oversized_paper_50mb_rejected_and_dlq(self) -> None:
        mock_dlq = MockDLQ()
        mock_blob = MockBlobStorage()
        mock_producer = MockProducer()
        mock_downloader = MockDownloader(bytes_size=55_000_000)  # > 50MB
        station = ArxivPaperIngestionStation(
            api=None,  # type: ignore
            downloader=mock_downloader,
            repo=MockRepo(),
            producer=mock_producer,
            blob_storage=mock_blob,
            dlq=mock_dlq,
            max_raw_paper_size_bytes=52_428_800,  # 50MB
        )
        paper = PaperMetadata(
            arxiv_id="2405.99999",
            title="Giant Paper",
            abstract="Very large",
            authors=["Big Author"],
            primary_category="cs.AI",
            document_url="https://arxiv.org/pdf/2405.99999.pdf",
        )
        records = station.download([paper], save_log=False)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].error, "PAPER_EXCEEDS_MAX_SIZE_50MB")

        # Verify routed to DLQ
        self.assertEqual(len(mock_dlq.failures), 1)
        self.assertEqual(mock_dlq.failures[0]["error_type"], "PaperExceedsMaxSizeError")
        self.assertTrue(mock_dlq.failures[0]["raw_pdf_burned"])

    def test_drop_and_burn_on_extraction_failure(self) -> None:
        mock_blob = MockBlobStorage()
        mock_lake = MockParquetLake()
        mock_dlq = MockDLQ()
        mock_producer = MockProducer()
        mock_repo = MockRepo()
        # Stage raw PDF in MinIO
        mock_blob.put_blob("raw-arxiv-pdfs", "raw/2405.11111.pdf", b"%PDF-corrupt-data")

        # Station with extractor that throws exception
        station = ArxivPaperStructuringStation(
            repo=mock_repo,
            extractor=MockExtractor(should_fail=True),
            producer=mock_producer,
            blob_storage=mock_blob,
            parquet_lake=mock_lake,
            parquet_serializer=PyArrowHierarchicalParquetSerializer(),
            dlq=mock_dlq,
        )

        entry = IngestRecord(native_id="2405.11111", document_url="https://arxiv.org/pdf/2405.11111.pdf", bytes_size=1024)
        meta = PaperMetadata(
            arxiv_id="2405.11111",
            title="Corrupted Paper",
            abstract="Abstract",
            authors=["Author"],
            primary_category="cs.AI",
        )
        res = station.process_one(entry, meta)

        self.assertEqual(res["status"], "quarantined")
        # Assert Drop-and-Burn called: raw PDF burned from MinIO immediately
        self.assertIn("raw-arxiv-pdfs/raw/2405.11111.pdf", mock_blob.burned_keys)
        self.assertFalse(mock_blob.blob_exists("raw-arxiv-pdfs", "raw/2405.11111.pdf"))

        # Assert failure routed to DLQ
        self.assertEqual(len(mock_dlq.failures), 1)
        self.assertEqual(mock_dlq.failures[0]["native_id"], "2405.11111")
        self.assertTrue(mock_dlq.failures[0]["raw_pdf_burned"])

    def test_drop_and_burn_and_parquet_lake_on_success(self) -> None:
        mock_blob = MockBlobStorage()
        mock_lake = MockParquetLake()
        mock_dlq = MockDLQ()
        mock_producer = MockProducer()
        mock_repo = MockRepo()
        mock_blob.put_blob("raw-arxiv-pdfs", "raw/2405.22222.pdf", b"%PDF-1.4 valid binary")

        station = ArxivPaperStructuringStation(
            repo=mock_repo,
            extractor=MockExtractor(should_fail=False),
            producer=mock_producer,
            blob_storage=mock_blob,
            parquet_lake=mock_lake,
            parquet_serializer=PyArrowHierarchicalParquetSerializer(),
            dlq=mock_dlq,
        )

        entry = IngestRecord(native_id="2405.22222", document_url="https://arxiv.org/pdf/2405.22222.pdf", bytes_size=1024)
        meta = PaperMetadata(
            arxiv_id="2405.22222",
            title="Success Paper",
            abstract="Valid abstract for neural representations and graph reasoning in artificial intelligence research. " * 5,
            authors=["Valid Author"],
            primary_category="cs.AI",
        )
        res = station.process_one(entry, meta)

        self.assertIn(res["status"], ("accepted", "flagged"))
        # Assert Parquet stored in MinIO lake
        lake_key = "category=cs.AI/2405.22222.parquet"
        self.assertTrue(mock_lake.parquet_exists("arxiv-parquet-lake", lake_key))

        # Assert Drop-and-Burn: raw PDF burned from MinIO
        self.assertIn("raw-arxiv-pdfs/raw/2405.22222.pdf", mock_blob.burned_keys)
        self.assertFalse(mock_blob.blob_exists("raw-arxiv-pdfs", "raw/2405.22222.pdf"))

        # Assert completion event emitted to Kafka json-extracted topic
        extracted_events = [e for e in mock_producer.events if e["topic"] == "json-extracted"]
        self.assertEqual(len(extracted_events), 1)
        self.assertEqual(extracted_events[0]["payload"]["arxiv_id"], "2405.22222")
        self.assertTrue(extracted_events[0]["payload"]["raw_pdf_burned"])

    def test_idempotency_skip_existing_in_lake(self) -> None:
        mock_blob = MockBlobStorage()
        mock_lake = MockParquetLake()
        mock_producer = MockProducer()
        mock_repo = MockRepo()

        # Simulate paper already in Parquet lake
        lake_key = "category=cs.AI/2405.33333.parquet"
        mock_lake.store_parquet("arxiv-parquet-lake", lake_key, b"PAR1existingdataPAR1")

        # Duplicate staged PDF in MinIO
        mock_blob.put_blob("raw-arxiv-pdfs", "raw/2405.33333.pdf", b"%PDF-duplicate")

        station = ArxivPaperStructuringStation(
            repo=mock_repo,
            extractor=MockExtractor(should_fail=False),
            producer=mock_producer,
            blob_storage=mock_blob,
            parquet_lake=mock_lake,
            parquet_serializer=PyArrowHierarchicalParquetSerializer(),
            allow_overwrite_existing=False,  # Skip existing
        )

        entry = IngestRecord(native_id="2405.33333", document_url="https://arxiv.org/pdf/2405.33333.pdf", bytes_size=1024)
        meta = PaperMetadata(
            arxiv_id="2405.33333",
            title="Duplicate Paper",
            abstract="Abstract",
            authors=["Author"],
            primary_category="cs.AI",
        )
        res = station.process_one(entry, meta)

        self.assertEqual(res["status"], "cached")
        self.assertEqual(res["reasons"], ["ALREADY_EXISTS_IN_DATA_LAKE_SKIPPED"])
        # Verify duplicate staged PDF was burned immediately
        self.assertIn("raw-arxiv-pdfs/raw/2405.33333.pdf", mock_blob.burned_keys)


if __name__ == "__main__":
    unittest.main()
