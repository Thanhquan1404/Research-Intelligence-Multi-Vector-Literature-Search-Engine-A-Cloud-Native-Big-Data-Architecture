"""Offline integration tests for application use cases and filesystem persistence."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from application.audit_papers import AuditPapersUseCase
from application.check_health import CheckHealthUseCase
from application.ingest_papers import IngestPapersUseCase
from application.process_papers import ProcessPapersUseCase
from domain.models import IngestRecord, PaperMetadata, Section
from infrastructure.event_emitter import JsonlEventEmitter
from infrastructure.filesystem_repo import FilesystemDocumentRepository
from shared.config import Settings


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
    def test_end_to_end_use_cases_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(data_dir=Path(tmp) / "data")
            settings.ensure_dirs()
            repo = FilesystemDocumentRepository(settings)
            api = _FakeApi()
            downloader = _FakeDownloader(settings.raw_dir)
            extractor = _FakeExtractor()

            health = CheckHealthUseCase(api=api, repo=repo).execute()
            self.assertEqual(health["status"], "OK")
            self.assertTrue((settings.health_dir / "health_check.json").exists())

            papers, records = IngestPapersUseCase(
                api=api,
                downloader=downloader,
                repo=repo,
                extractor=extractor,
            ).execute(categories=["cs.AI"], limit=5, save_text=True)
            self.assertEqual(len(papers), 1)
            self.assertEqual(len(records), 1)
            self.assertTrue((settings.extracted_dir / "arxiv_2611_99999v1.txt").exists())

            emitter = JsonlEventEmitter(settings.events_dir, run_id="test-run")
            summary = ProcessPapersUseCase(
                repo=repo,
                extractor=extractor,
                api=api,
                emitter=emitter,
                settings=settings,
            ).process_from_access_log()
            self.assertEqual(summary["total"], 1)
            self.assertEqual(summary["counts"]["accepted"], 1)
            self.assertTrue(settings.summary_json.exists())
            self.assertTrue(settings.summary_csv.exists())

            event_files = list(settings.events_dir.glob("events_*.jsonl"))
            self.assertEqual(len(event_files), 1)
            event_types = [
                json.loads(line)["type"]
                for line in event_files[0].read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertIn("run.started", event_types)
            self.assertIn("paper.completed", event_types)
            self.assertIn("run.completed", event_types)

            audit = AuditPapersUseCase(repo=repo, settings=settings).execute()
            self.assertEqual(audit["total_fresh"], 1)
            self.assertTrue(audit["passed"])

            # Verify slugified PDF filename discovery (dots -> underscores)
            slug_pdf = settings.raw_dir / "arxiv_2611_13912v1_deadbeef00.pdf"
            slug_pdf.write_bytes(b"%PDF-1.4\n")
            self.assertEqual(repo.find_raw_pdf("2611.13912v1"), slug_pdf)

            # Verify offline reprocess_all reuses v0.3.json front_matter cleanly
            proc_uc = ProcessPapersUseCase(
                repo=repo,
                extractor=extractor,
                api=api,
                settings=settings,
            )
            re_summary, skipped = proc_uc.reprocess_all()
            self.assertEqual(skipped, [])
            self.assertEqual(re_summary["total"], 1)
            self.assertEqual(re_summary["counts"]["accepted"], 1)


if __name__ == "__main__":
    unittest.main()
