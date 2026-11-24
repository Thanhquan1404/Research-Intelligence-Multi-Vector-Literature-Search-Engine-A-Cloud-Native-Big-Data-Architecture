"""Live integration test against running Kafka broker and MinIO object storage."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from configs.kafka_streaming_orchestration_config import (
    KafkaStreamingOrchestrationConfig,
)
from configs.minio_storage_service_config import MinioStorageServiceConfig
from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.paper_download_record import IngestRecord


class MockLiveExtractor:
    def extract_sections(self, pdf_path: Path) -> tuple[list[Section], str]:
        s1 = Section(heading="1. Introduction", content="Neural representation learning " * 100, level=1)
        s2 = Section(heading="2. Methodology", content="Sparse graph algorithm " * 100, level=1)
        s3 = Section(heading="3. Experimental Results", content="Evaluation benchmarks " * 100, level=1)
        s4 = Section(heading="4. Conclusion", content="Concluding remarks " * 100, level=1)
        text = " ".join([s1.content, s2.content, s3.content, s4.content])
        return [s1, s2, s3, s4], text


import socket
import scripts.environment_bootstrap  # Ensures .env is loaded


def _is_broker_available(host: str = "localhost", port: int = 9092) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return True
    except OSError:
        return False


def _is_minio_available() -> bool:
    try:
        cfg = MinioStorageServiceConfig.from_env()
        host, port_str = cfg.endpoint_url.split(":")
        with socket.create_connection((host, int(port_str)), timeout=1.0):
            return True
    except Exception:
        return False


@unittest.skipUnless(
    _is_broker_available() and _is_minio_available(),
    "Live Kafka broker or MinIO storage is not running.",
)
class TestLiveKafkaMinioPipeline(unittest.TestCase):
    """Verify live Kafka topic publishing, MinIO Drop-and-Burn, and Parquet persistence."""

    def setUp(self) -> None:
        self.kafka_config = KafkaStreamingOrchestrationConfig(
            enabled=True,
            bootstrap_servers="localhost:9092",
        )
        self.minio_config = MinioStorageServiceConfig.from_env()
        self.container = PipelineDependencyInjectionContainer(
            kafka_config=self.kafka_config,
            minio_config=self.minio_config,
        )

    def test_live_drop_and_burn_and_parquet_lake_flow(self) -> None:
        producer = self.container.get_streaming_producer()
        blob_storage = self.container.get_transient_blob_storage()
        parquet_lake = self.container.get_parquet_data_lake()
        serializer = self.container.get_parquet_serializer()
        dlq = self.container.get_dead_letter_queue()

        test_aid = "2405.live999"
        raw_key = f"raw/{test_aid}.pdf"
        lake_key = f"category=cs.AI/{test_aid}.parquet"

        # 1. Stage raw PDF into MinIO raw-arxiv-pdfs
        pdf_bytes = b"%PDF-1.4 mock binary stream for live integration test\n" * 50
        blob_storage.put_blob("raw-arxiv-pdfs", raw_key, pdf_bytes)
        self.assertTrue(blob_storage.blob_exists("raw-arxiv-pdfs", raw_key))

        # 2. Publish to arvix-urls and pdf-ready
        producer.publish(
            topic="arvix-urls",
            key=test_aid,
            event_type="paper.discovered",
            payload={"arxiv_id": test_aid, "title": "Live Test Paper", "primary_category": "cs.AI"},
        )
        producer.publish(
            topic="pdf-ready",
            key=test_aid,
            event_type="pdf.staged",
            payload={"arxiv_id": test_aid, "s3_bucket": "raw-arxiv-pdfs", "s3_key": raw_key},
        )
        producer.flush()

        # 3. Create structuring station and process paper
        station = self.container.build_structuring_station()
        station._extractor = MockLiveExtractor()

        entry = IngestRecord(
            native_id=test_aid,
            document_url=f"https://arxiv.org/pdf/{test_aid}.pdf",
            status=200,
            bytes_size=len(pdf_bytes),
        )
        meta = PaperMetadata(
            arxiv_id=test_aid,
            title="Live Kafka and MinIO Integration Paper",
            abstract="This paper proves live distributed streaming and Drop-and-Burn Parquet data lake architecture. " * 5,
            authors=["Antigravity Agent"],
            primary_category="cs.AI",
            all_categories=["cs.AI"],
        )

        res = station.process_one(entry, meta)

        # 4. Verify quality gate outcome
        self.assertIn(res["status"], ("accepted", "flagged"))

        # 5. Verify Parquet committed to MinIO data lake
        self.assertTrue(parquet_lake.parquet_exists("arxiv-parquet-lake", lake_key))
        stored_parquet_bytes = parquet_lake.read_parquet("arxiv-parquet-lake", lake_key)
        self.assertTrue(stored_parquet_bytes.startswith(b"PAR1"))

        # 6. Verify 🔥 DROP-AND-BURN: Raw PDF is completely deleted from MinIO staging!
        self.assertFalse(
            blob_storage.blob_exists("raw-arxiv-pdfs", raw_key),
            "Drop-and-Burn FAILED: Raw PDF still exists in MinIO raw-arxiv-pdfs staging bucket!",
        )

        # 7. Clean up test table in lake
        minio_client = blob_storage._client  # type: ignore
        minio_client.remove_object("arxiv-parquet-lake", lake_key)


if __name__ == "__main__":
    unittest.main()
