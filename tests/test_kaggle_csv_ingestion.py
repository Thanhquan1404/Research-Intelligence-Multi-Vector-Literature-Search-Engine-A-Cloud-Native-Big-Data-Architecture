"""Unit tests for Kaggle CSV bounded chunked streaming, ID normalization, and batch use case."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.application.use_cases.run_kaggle_csv_ingestion_use_case import (
    RunKaggleCsvIngestionUseCase,
)
from src.infrastructure.adapters.chunked_kaggle_csv_paper_reader_adapter import (
    ChunkedKaggleCsvPaperReaderAdapter,
)
from src.shared.kaggle_arxiv_id_normalizer import (
    normalize_kaggle_arxiv_id,
    parse_kaggle_authors,
)


class TestKaggleCsvIngestion(unittest.TestCase):
    """Verify Kaggle ID normalization, bounded CSV streaming, and checkpointed batching."""

    def test_normalize_kaggle_arxiv_id_handles_abs_and_legacy(self) -> None:
        self.assertEqual(normalize_kaggle_arxiv_id("abs-2606.06332v1"), "2606.06332v1")
        self.assertEqual(normalize_kaggle_arxiv_id("cs-9308101v1"), "cs/9308101v1")
        self.assertEqual(normalize_kaggle_arxiv_id("2401.12345v2"), "2401.12345v2")
        self.assertEqual(parse_kaggle_authors("['Alice', 'Bob']"), ["Alice", "Bob"])

    def test_chunked_csv_reader_handles_multiline_and_resume_offset(self) -> None:
        csv_content = (
            "id,title,category,category_code,published_date,updated_date,authors,first_author,summary,summary_word_count\n"
            "cs-9308101v1,Dynamic Backtracking,AI,cs.AI,8/1/93,8/1/93,['M. L. Ginsberg'],M. L. Ginsberg,\"Line one\nline two summary\",4\n"
            "abs-2606.06332v1,Bentkus E-Values,Stats,math.ST,06/04/26,06/04/26,\"['A', 'B']\",A,Short summary here,3\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.csv"
            p.write_text(csv_content, encoding="utf-8")
            reader = ChunkedKaggleCsvPaperReaderAdapter(csv_path=p)
            chunks = list(reader.stream_chunks(chunk_size_bytes=5 * 1024 * 1024))
            self.assertEqual(len(chunks), 1)
            papers, next_off = chunks[0]
            self.assertEqual([x.arxiv_id for x in papers], ["cs/9308101v1", "2606.06332v1"])
            self.assertEqual(papers[0].document_url, "https://arxiv.org/pdf/cs/9308101v1.pdf")
            self.assertEqual(papers[1].document_url, "https://arxiv.org/pdf/2606.06332v1.pdf")
            self.assertEqual(papers[0].abstract, "Line one line two summary")

            # Resuming from next_off yields no duplicate rows
            resumed = list(reader.stream_chunks(start_byte_offset=next_off))
            self.assertEqual(resumed, [])

    def test_use_case_skips_existing_ids_and_batches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.csv"
            rows = ["id,title,category,category_code,published_date,updated_date,authors,first_author,summary,summary_word_count\n"]
            for i in range(1, 5):
                rows.append(f"abs-2606.0000{i}v1,Title {i},AI,cs.AI,1/1/26,1/1/26,['A'],A,Summary {i},2\n")
            p.write_text("".join(rows), encoding="utf-8")

            reader = ChunkedKaggleCsvPaperReaderAdapter(csv_path=p)
            downloaded_batches: list[list[str]] = []

            class _MockIngest:
                def download(self, papers, *, save_log: bool = True):
                    downloaded_batches.append([x.arxiv_id for x in papers])
                    return [SimpleNamespace(error=None) for _ in papers]

            class _MockStructuring:
                def execute(self):
                    return SimpleNamespace(details={"summary": {"counts": {"accepted": 2, "flagged": 0}}})

            class _MockVectorization:
                def execute(self):
                    return SimpleNamespace(details={"papers_vectorized": 2})

            class _MockDocRepo:
                def save_discovered_papers(self, papers):
                    pass

            class _MockVecRepo:
                def list_existing_arxiv_ids(self):
                    return {"2606.00001v1"}

            ckpt = Path(tmp) / "ckpt.json"
            uc = RunKaggleCsvIngestionUseCase(
                csv_stream=reader,
                ingest_station=_MockIngest(),
                structuring_station=_MockStructuring(),
                vectorization_station=_MockVectorization(),
                doc_repo=_MockDocRepo(),
                vector_repo=_MockVecRepo(),
                checkpoint_path=ckpt,
            )
            summary = uc.execute(limit=3, batch_size=2)
            self.assertEqual(summary.papers_attempted, 3)
            self.assertEqual(downloaded_batches, [["2606.00002v1", "2606.00003v1"], ["2606.00004v1"]])
            self.assertTrue(ckpt.exists())


if __name__ == "__main__":
    unittest.main()
