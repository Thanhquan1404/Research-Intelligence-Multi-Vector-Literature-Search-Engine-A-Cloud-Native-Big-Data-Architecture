"""Application use case: stream Kaggle arXiv CSV in 5-10 MB chunks and run Burn-Mode pipeline."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)
from src.application.stations.arxiv_paper_structuring_station import (
    ArxivPaperStructuringStation,
)
from src.application.stations.arxiv_paper_vectorization_station import (
    ArxivPaperVectorizationStation,
)
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.ports.kaggle_csv_paper_stream_port import KaggleCsvPaperStreamPort
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.rejected_paper_registry_port import (
    NullRejectedPaperRegistry,
    RejectedPaperRegistryPort,
)
from src.domain.repositories.arxiv_paper_repository_port import DocumentRepositoryPort
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class KaggleIngestionSummary:
    """Consolidated summary of a chunked Kaggle CSV ingestion run."""

    batches_executed: int
    papers_attempted: int
    papers_downloaded: int
    papers_structured: int
    papers_vectorized: int
    last_byte_offset: int
    duration_seconds: float


class RunKaggleCsvIngestionUseCase:
    """Streams Kaggle CSV IDs in 5-10 MB chunks and executes 50-paper Burn-Mode batches."""

    def __init__(
        self,
        *,
        csv_stream: KaggleCsvPaperStreamPort,
        ingest_station: ArxivPaperIngestionStation,
        structuring_station: ArxivPaperStructuringStation,
        vectorization_station: ArxivPaperVectorizationStation,
        doc_repo: DocumentRepositoryPort,
        vector_repo: PaperVectorRepositoryPort,
        rejected_registry: RejectedPaperRegistryPort | None = None,
        abstract_quality_gate: PaperTextQualityGateEvaluator | None = None,
        abstract_preprocessor: PaperNlpTextPreprocessor | None = None,
        checkpoint_path: str | Path = "data/worker/kaggle_csv_checkpoint.json",
    ) -> None:
        self._csv_stream = csv_stream
        self._ingest = ingest_station
        self._structuring = structuring_station
        self._vectorization = vectorization_station
        self._doc_repo = doc_repo
        self._vector_repo = vector_repo
        self._rejected_registry = rejected_registry or NullRejectedPaperRegistry()
        self._abstract_gate = abstract_quality_gate
        self._abstract_preprocessor = abstract_preprocessor or PaperNlpTextPreprocessor()
        self._checkpoint_path = Path(checkpoint_path)

    def _load_checkpoint(self) -> int:
        if not self._checkpoint_path.exists():
            return 0
        try:
            data = json.loads(self._checkpoint_path.read_text(encoding="utf-8"))
            return max(0, int(data.get("byte_offset", 0)))
        except Exception:
            return 0

    def _save_checkpoint(self, byte_offset: int, vectorized_total: int) -> None:
        self._checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._checkpoint_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(
                {
                    "byte_offset": byte_offset,
                    "vectorized_total": vectorized_total,
                    "updated_at_epoch": round(time.time(), 2),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        os.replace(tmp, self._checkpoint_path)

    def reset_checkpoint(self) -> None:
        """Remove saved byte-offset checkpoint so streaming starts from row 0."""
        self._checkpoint_path.unlink(missing_ok=True)

    def _passes_abstract_gate(self, paper: PaperMetadata) -> bool:
        if self._abstract_gate is None:
            return True
        clean_abs = self._abstract_preprocessor.clean_text(paper.abstract or "")
        return self._abstract_gate.evaluate(clean_abs).passed

    def _run_batch(self, batch: list[PaperMetadata]) -> tuple[int, int, int]:
        self._doc_repo.save_discovered_papers(batch)
        records = self._ingest.download(batch, save_log=True)
        downloaded = sum(1 for r in records if r.error is None)

        struct_res = self._structuring.execute()
        struct_summary = (struct_res.details or {}).get("summary", {})
        counts = struct_summary.get("counts", {})
        structured = int(counts.get("accepted", 0)) + int(counts.get("flagged", 0))

        vec_res = self._vectorization.execute()
        vec_details = vec_res.details or {}
        vectorized = int(vec_details.get("papers_vectorized", 0))
        return downloaded, structured, vectorized

    def execute(
        self,
        *,
        limit: int = 10_000,
        batch_size: int = 50,
        chunk_size_mb: int = 8,
        categories: list[str] | None = None,
        reset_checkpoint: bool = False,
    ) -> KaggleIngestionSummary:
        """Stream unseen IDs from Kaggle CSV and run 50-paper Burn-Mode batches up to limit."""
        started = time.perf_counter()
        if reset_checkpoint:
            self.reset_checkpoint()

        start_offset = self._load_checkpoint()
        existing_ids: set[str] = set()
        if hasattr(self._vector_repo, "list_existing_arxiv_ids"):
            existing_ids = set(self._vector_repo.list_existing_arxiv_ids())
        rejected_ids = set(self._rejected_registry.load_rejected_ids())

        chunk_bytes = max(5, min(10, int(chunk_size_mb))) * 1024 * 1024
        effective_batch_size = max(1, int(batch_size))

        batches_executed = 0
        total_attempted = 0
        total_downloaded = 0
        total_structured = 0
        total_vectorized = 0
        last_offset = start_offset
        pending_batch: list[PaperMetadata] = []

        for chunk_papers, next_offset in self._csv_stream.stream_chunks(
            chunk_size_bytes=chunk_bytes,
            categories=categories,
            start_byte_offset=start_offset,
        ):
            for paper in chunk_papers:
                if total_attempted + len(pending_batch) >= limit:
                    break
                if paper.arxiv_id in existing_ids or paper.arxiv_id in rejected_ids:
                    continue
                if not self._passes_abstract_gate(paper):
                    rejected_ids.add(paper.arxiv_id)
                    continue
                existing_ids.add(paper.arxiv_id)
                pending_batch.append(paper)

                target_for_batch = min(effective_batch_size, limit - total_attempted)
                if len(pending_batch) >= target_for_batch:
                    dl, st, vec = self._run_batch(pending_batch)
                    batches_executed += 1
                    total_attempted += len(pending_batch)
                    total_downloaded += dl
                    total_structured += st
                    total_vectorized += vec
                    pending_batch = []
                    self._save_checkpoint(next_offset, total_vectorized)
                    logger.info(
                        "Kaggle CSV batch %d: attempted=%d/%d dl=%d struct=%d vec=%d",
                        batches_executed,
                        total_attempted,
                        limit,
                        total_downloaded,
                        total_structured,
                        total_vectorized,
                    )

            last_offset = next_offset
            self._save_checkpoint(last_offset, total_vectorized)
            if total_attempted >= limit:
                break

        if pending_batch and total_attempted < limit:
            dl, st, vec = self._run_batch(pending_batch)
            batches_executed += 1
            total_attempted += len(pending_batch)
            total_downloaded += dl
            total_structured += st
            total_vectorized += vec
            self._save_checkpoint(last_offset, total_vectorized)

        return KaggleIngestionSummary(
            batches_executed=batches_executed,
            papers_attempted=total_attempted,
            papers_downloaded=total_downloaded,
            papers_structured=total_structured,
            papers_vectorized=total_vectorized,
            last_byte_offset=last_offset,
            duration_seconds=round(time.perf_counter() - started, 3),
        )
