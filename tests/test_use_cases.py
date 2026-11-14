"""Offline integration tests for application stations, use cases, and filesystem persistence."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from configs.arxiv_pipeline_orchestration_config import (
    ArxivPipelineOrchestrationConfig,
)
from configs.filesystem_storage_path_config import StoragePathConfig
from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)
from src.application.stations.arxiv_api_connectivity_health_station import (
    ArxivApiConnectivityHealthStation,
)
from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)
from src.application.stations.arxiv_paper_structuring_station import (
    ArxivPaperStructuringStation,
)
from src.application.stations.arxiv_quality_audit_station import (
    ArxivQualityAuditStation,
)
from src.application.use_cases.run_arxiv_pipeline_use_case import (
    RunArxivPipelineUseCase,
)
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.hierarchical_paper_section import Section
from src.domain.entities.paper_download_record import IngestRecord
from src.infrastructure.adapters.daily_rotating_jsonl_event_emitter import (
    JsonlEventEmitter,
)
from src.infrastructure.repositories.filesystem_arxiv_paper_repository import (
    FilesystemDocumentRepository,
)


class _FakeApi:
    def check_connectivity(self) -> dict:
        return {"source": "arxiv", "status": "OK", "http": 200, "detail": "ok"}

    def discover_by_category(self, category: str, max_results: int) -> list[PaperMetadata]:
        return [
            PaperMetadata(
                arxiv_id="2611.99999v1",
                title="Structured arXiv Paper",
                abstract="An abstract with sufficient length for the quality gate check. " * 3,
                authors=["Ada Lovelace"],
                primary_category=category,
                all_categories=[category],
                published="2026-11-10T00:00:00Z",
                url="https://arxiv.org/abs/2611.99999v1",
                document_url="https://arxiv.org/pdf/2611.99999v1.pdf",
            )
        ][:max_results]

    def fetch_metadata_batch(self, arxiv_ids: list[str]) -> dict[str, PaperMetadata]:
        return {}


class _FakeDownloader:
    def __init__(self, raw_dir: Path) -> None:
        self._raw_dir = raw_dir

    def download_pdf(self, arxiv_id: str, pdf_url: str, *, force: bool = False) -> IngestRecord:
        self._raw_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = self._raw_dir / f"arxiv_{arxiv_id}_fake.pdf"
        pdf_path.write_bytes(b"%PDF-1.4\n%fake\n")
        return IngestRecord(
            native_id=arxiv_id,
            document_url=pdf_url,
            status=200,
            raw_path=str(pdf_path),
            bytes_size=pdf_path.stat().st_size,
        )


class _FakeExtractor:
    def extract_full_text(self, pdf_path: Path) -> str:
        return "Introduction\nIntro body\nMethod\nMethod body\nResults\nResult body\nConclusion\nEnd"

    def extract_sections(self, pdf_path: Path, full_text: str | None = None) -> tuple[list[Section], str]:
        sections = [
            Section(level=1, heading="1 Introduction", content="Intro " * 80),
            Section(level=1, heading="2 Methodology", content="Method " * 80),
            Section(level=1, heading="3 Experimental Results", content="Result " * 80),
            Section(level=1, heading="4 Conclusion", content="Conclusion " * 80),
        ]
        full = "\n".join(f"{s.heading}\n{s.content}" for s in sections)
        return sections, full


class UseCasesOfflineTests(unittest.TestCase):
    def test_end_to_end_stations_and_use_case_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = StoragePathConfig(data_dir=Path(tmp) / "data")
            storage.ensure_dirs()
            repo = FilesystemDocumentRepository(storage)
            api = _FakeApi()
            downloader = _FakeDownloader(storage.raw_dir)
            extractor = _FakeExtractor()
            emitter = JsonlEventEmitter(storage.events_dir, run_id="test-run")

            health_station = ArxivApiConnectivityHealthStation(api=api, repo=repo)
            health_res = health_station.execute()
            self.assertEqual(health_res.status, "OK")
            self.assertTrue((storage.health_dir / "health_check.json").exists())

            ingest_station = ArxivPaperIngestionStation(
                api=api,
                downloader=downloader,
                repo=repo,
                categories=["cs.AI"],
                limit=5,
            )
            ingest_res = ingest_station.execute()
            self.assertEqual(ingest_res.status, "OK")
            self.assertEqual(ingest_res.details["downloaded_count"], 1)

            structuring_station = ArxivPaperStructuringStation(
                repo=repo,
                extractor=extractor,
                api=api,
                emitter=emitter,
            )
            struct_res = structuring_station.execute()
            self.assertEqual(struct_res.status, "OK")
            summary = struct_res.details["summary"]
            self.assertEqual(summary["total"], 1)
            self.assertEqual(summary["counts"]["accepted"], 1)
            self.assertTrue(storage.summary_json.exists())
            self.assertTrue(storage.summary_csv.exists())

            audit_station = ArxivQualityAuditStation(repo=repo)
            audit_res = audit_station.execute()
            self.assertEqual(audit_res.status, "OK")
            self.assertTrue(audit_res.details["passed"])

            # Verify through RunArxivPipelineUseCase
            use_case = RunArxivPipelineUseCase(
                health_station=health_station,
                ingest_station=ingest_station,
                structuring_station=structuring_station,
                audit_station=audit_station,
            )
            pipeline_result = use_case.execute()
            self.assertEqual(pipeline_result["status"], "OK")
            self.assertEqual(len(pipeline_result["station_results"]), 4)

            # Verify slugified PDF discovery
            slug_pdf = storage.raw_dir / "arxiv_2611_13912v1_deadbeef00.pdf"
            slug_pdf.write_bytes(b"%PDF-1.4\n")
            self.assertEqual(repo.find_raw_pdf("2611.13912v1"), slug_pdf)

            # Verify reprocess_all
            re_summary, skipped = structuring_station.reprocess_all()
            self.assertEqual(skipped, [])
            self.assertEqual(re_summary["total"], 1)
            self.assertEqual(re_summary["counts"]["accepted"], 1)


if __name__ == "__main__":
    unittest.main()
