"""Application use case orchestrating LitSearch golden dataset creation, 10k ingestion, and Recall@K evaluation."""

from __future__ import annotations

import concurrent.futures
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)
from src.domain.ports.litsearch_dataset_port import LitSearchDatasetPort
from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.parquet_data_lake_storage_port import ParquetDataLakeStoragePort
from src.domain.ports.postgres_storage_telemetry_port import PostgresStorageTelemetryPort
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.services.litsearch_text_structuring_service import (
    LitSearchTextStructuringService,
)
from src.domain.services.paper_embedding_aggregator import PaperEmbeddingAggregator
from src.domain.services.retrieval_recall_metrics_calculator import (
    RetrievalRecallMetricsCalculator,
)
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)

logger = logging.getLogger(__name__)


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.tmp.{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


class RunLitSearchBenchmarkUseCase:
    """Runs Priority 1 LitSearch benchmark: golden dataset, 10k Burn-mode ingestion, and Recall@K."""

    def __init__(
        self,
        *,
        dataset_port: LitSearchDatasetPort,
        embedding_port: SpecterModelEmbeddingPort,
        vector_repo: PaperVectorRepositoryPort,
        parquet_lake: ParquetDataLakeStoragePort,
        parquet_serializer: HierarchicalPaperParquetSerializerPort,
        search_handler: MultiVectorSearchHandler,
        minio_telemetry: MinioStorageTelemetryPort | None = None,
        postgres_telemetry: PostgresStorageTelemetryPort | None = None,
        structuring_service: LitSearchTextStructuringService | None = None,
        metrics_calculator: RetrievalRecallMetricsCalculator | None = None,
        benchmark_dir: Path | str = "benchmark/LitSearch",
        parquet_lake_bucket: str = "arxiv-parquet-lake",
        raw_pdf_bucket: str = "raw-arxiv-pdfs",
        batch_size: int = 32,
        upload_workers: int = 8,
    ) -> None:
        self._dataset = dataset_port
        self._embedding = embedding_port
        self._vector_repo = vector_repo
        self._parquet_lake = parquet_lake
        self._parquet_serializer = parquet_serializer
        self._search_handler = search_handler
        self._minio_tel = minio_telemetry
        self._pg_tel = postgres_telemetry
        self._structurer = structuring_service or LitSearchTextStructuringService()
        self._metrics = metrics_calculator or RetrievalRecallMetricsCalculator()
        self._dir = Path(benchmark_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._parquet_bucket = parquet_lake_bucket
        self._raw_bucket = raw_pdf_bucket
        self._batch_size = max(1, batch_size)
        self._upload_workers = max(1, upload_workers)

        dim = (
            embedding_port.get_embedding_dimension()
            if hasattr(embedding_port, "get_embedding_dimension")
            else 768
        )
        self._vector_gate = VectorMathematicalIntegrityGate(expected_dimension=dim)
        self._aggregator = PaperEmbeddingAggregator(alpha=0.6, integrity_gate=self._vector_gate)

    @property
    def golden_dataset_path(self) -> Path:
        return self._dir / "golden_dataset.json"

    @property
    def ingestion_checkpoint_path(self) -> Path:
        return self._dir / "ingestion_checkpoint.json"

    @property
    def evaluation_checkpoint_path(self) -> Path:
        return self._dir / "evaluation_checkpoint.json"

    @property
    def evaluation_report_path(self) -> Path:
        return self._dir / "evaluation_report.json"

    def _capture_storage_snapshot(self) -> dict[str, Any]:
        snap: dict[str, Any] = {"captured_at_utc": datetime.now(timezone.utc).isoformat()}
        if self._minio_tel is not None:
            raw_stats = self._minio_tel.get_bucket_telemetry(self._raw_bucket)
            lake_stats = self._minio_tel.get_bucket_telemetry(self._parquet_bucket)
            snap["raw_pdf_bucket"] = raw_stats
            snap["parquet_lake_bucket"] = lake_stats
        if self._pg_tel is not None:
            snap["pgvector_store"] = self._pg_tel.get_pgvector_domain_summary()
        return snap

    def initialize_golden_dataset(self, *, force: bool = False) -> list[dict[str, Any]]:
        """Stage 1: Build benchmark/LitSearch/golden_dataset.json with query + paper_id."""
        if self.golden_dataset_path.exists() and not force:
            existing = json.loads(self.golden_dataset_path.read_text(encoding="utf-8"))
            if isinstance(existing, list) and existing:
                return existing

        queries = self._dataset.load_queries()
        _atomic_write_json(self.golden_dataset_path, queries)
        return queries

    def _process_ingestion_batch(
        self,
        batch_rows: list[dict[str, Any]],
    ) -> tuple[int, int]:
        """Structure Parquet, upload in parallel to MinIO, batch-embed with SPECTER2, upsert PgVector."""
        prepared: list[tuple[dict[str, Any], str, str, dict[str, Any], str]] = []
        for row in batch_rows:
            pid = str(row["paper_id"])
            title = str(row.get("title") or "").strip() or f"LitSearch Paper {pid}"
            abstract = str(row.get("abstract") or "")
            full_paper = str(row.get("full_paper") or "")
            citations = row.get("citations") or []

            doc, clean_abs, clean_meth = self._structurer.build_structured_document(
                paper_id=pid,
                title=title,
                abstract=abstract,
                full_paper=full_paper,
                citations=citations,
                category="LitSearch",
            )
            prompt_abs = (f"{title} [SEP] {clean_abs}" if clean_abs else title)[:4000]
            prompt_meth = clean_meth[:4000] if len(clean_meth) >= 80 else ""
            prepared.append((row, prompt_abs, prompt_meth, doc, clean_abs))

        # 1. Serialize & upload Parquet files concurrently to MinIO
        def _upload_one(item: tuple[dict[str, Any], str, str, dict[str, Any], str]) -> None:
            row, _, _, doc, _ = item
            pid = str(row["paper_id"])
            pq_bytes = self._parquet_serializer.serialize_document(doc)
            self._parquet_lake.store_parquet(
                self._parquet_bucket,
                f"category=LitSearch/{pid}.parquet",
                pq_bytes,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=self._upload_workers) as pool:
            list(pool.map(_upload_one, prepared))

        # 2. Batched SPECTER2 embedding (single call for abstracts + single call for methods)
        abs_prompts = [p[1] for p in prepared]
        abs_vectors = self._embedding.embed_texts(abs_prompts)

        meth_indices = [idx for idx, p in enumerate(prepared) if p[2]]
        meth_vectors_by_idx: dict[int, list[float]] = {}
        if meth_indices:
            meth_prompts = [prepared[idx][2] for idx in meth_indices]
            meth_vecs = self._embedding.embed_texts(meth_prompts)
            for idx, mvec in zip(meth_indices, meth_vecs):
                meth_vectors_by_idx[idx] = mvec

        # 3. Build validated PaperVectorRecords (reusing PaperEmbeddingAggregator + integrity gate)
        records: list[PaperVectorRecord] = []
        skipped = 0
        for idx, (row, _, _, _, clean_abs) in enumerate(prepared):
            pid = str(row["paper_id"])
            title = str(row.get("title") or "").strip() or f"LitSearch Paper {pid}"
            abs_vec = abs_vectors[idx]
            meth_vec = meth_vectors_by_idx.get(idx)
            try:
                rec = self._aggregator.aggregate(
                    arxiv_id=pid,
                    title=title,
                    primary_category="LitSearch",
                    abstract_vector=abs_vec,
                    chunks=[],
                    abstract_text=clean_abs,
                    method_vector_override=meth_vec,
                )
                records.append(rec)
            except Exception as exc:
                logger.warning("Skipping paper %s due to vector integrity check: %s", pid, exc)
                skipped += 1

        # 4. Batch persist into PostgreSQL pgvector
        if hasattr(self._vector_repo, "save_paper_vectors_batch"):
            written = self._vector_repo.save_paper_vectors_batch(records)
        else:
            for rec in records:
                self._vector_repo.save_paper_vector(rec)
            written = len(records)

        return written, skipped

    def ingest_corpus_subset(
        self,
        *,
        queries: list[dict[str, Any]],
        max_papers: int = 10_000,
        on_progress: Callable[[int, int, int, float], None] | None = None,
    ) -> dict[str, Any]:
        """Stage 2: Stream corpus_clean, ingesting all gold IDs + distractors up to max_papers."""
        t0 = time.perf_counter()
        gold_ids: set[str] = {
            str(pid) for q in queries for pid in (q.get("paper_id") or [])
        }
        distractor_quota = max(0, max_papers - len(gold_ids))

        existing_ids: set[str] = set()
        if hasattr(self._vector_repo, "list_existing_arxiv_ids"):
            existing_ids = set(self._vector_repo.list_existing_arxiv_ids())

        gold_seen = {gid for gid in gold_ids if gid in existing_ids}
        # Count seen distractors cleanly from 0 along the deterministic stream order
        distractors_collected = 0

        pending_batch: list[dict[str, Any]] = []
        ingested_now = 0
        skipped_now = 0
        scanned = 0

        for row in self._dataset.iter_corpus_clean():
            scanned += 1
            pid = str(row["paper_id"])
            is_gold = pid in gold_ids

            if is_gold:
                if pid in existing_ids or pid in gold_seen:
                    continue
                gold_seen.add(pid)
            else:
                if distractors_collected >= distractor_quota:
                    if len(gold_seen) >= len(gold_ids):
                        break
                    continue
                if pid in existing_ids:
                    distractors_collected += 1
                    continue
                distractors_collected += 1

            pending_batch.append(row)
            if len(pending_batch) >= self._batch_size:
                written, skipped = self._process_ingestion_batch(pending_batch)
                ingested_now += written
                skipped_now += skipped
                existing_ids.update(str(r["paper_id"]) for r in pending_batch)
                pending_batch.clear()

                elapsed = time.perf_counter() - t0
                rate = ingested_now / elapsed if elapsed > 0 else 0.0
                _atomic_write_json(
                    self.ingestion_checkpoint_path,
                    {
                        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                        "max_papers": max_papers,
                        "scanned": scanned,
                        "gold_covered": len(gold_seen),
                        "gold_total": len(gold_ids),
                        "distractors_collected": distractors_collected,
                        "ingested_this_run": ingested_now,
                        "skipped_this_run": skipped_now,
                        "elapsed_seconds": round(elapsed, 2),
                    },
                )
                if on_progress is not None:
                    on_progress(len(gold_seen) + distractors_collected, max_papers, ingested_now, rate)

            if len(gold_seen) >= len(gold_ids) and distractors_collected >= distractor_quota:
                break

        if pending_batch:
            written, skipped = self._process_ingestion_batch(pending_batch)
            ingested_now += written
            skipped_now += skipped
            existing_ids.update(str(r["paper_id"]) for r in pending_batch)
            pending_batch.clear()

        total_elapsed = round(time.perf_counter() - t0, 3)
        throughput = round(ingested_now / total_elapsed, 3) if total_elapsed > 0 else 0.0
        summary = {
            "target_papers": max_papers,
            "gold_ids_total": len(gold_ids),
            "gold_ids_covered": len(gold_seen),
            "distractors_collected": distractors_collected,
            "scanned_rows": scanned,
            "ingested_new_papers": ingested_now,
            "skipped_papers": skipped_now,
            "duration_seconds": total_elapsed,
            "throughput_papers_per_sec": throughput,
        }
        _atomic_write_json(self.ingestion_checkpoint_path, {**summary, "completed": True})
        return summary

    def evaluate_recall(
        self,
        *,
        queries: list[dict[str, Any]],
        max_queries: int | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[dict[str, Any]]:
        """Stage 3: Execute golden queries against MultiVectorSearchHandler with top_k=100."""
        target_queries = queries[:max_queries] if max_queries else queries
        records_by_qid: dict[int, dict[str, Any]] = {}

        if self.evaluation_checkpoint_path.exists():
            try:
                saved = json.loads(self.evaluation_checkpoint_path.read_text(encoding="utf-8"))
                if isinstance(saved, list):
                    for item in saved:
                        records_by_qid[int(item["query_id"])] = item
            except Exception:
                records_by_qid = {}

        total = len(target_queries)
        for idx, q_item in enumerate(target_queries, start=1):
            qid = int(q_item["query_id"])
            if qid in records_by_qid:
                continue

            resp = self._search_handler.handle(
                MultiVectorSearchRequestDTO(
                    query=str(q_item["query"]),
                    top_k=100,
                    force_high_load=False,
                )
            )
            retrieved_ids = [r.arxiv_id for r in resp.results]
            eval_res = self._metrics.evaluate_query(
                retrieved_ids=retrieved_ids,
                gold_ids=q_item["paper_id"],
            )
            records_by_qid[qid] = {
                "query_id": qid,
                "query_set": q_item.get("query_set", ""),
                "specificity": q_item.get("specificity", 0),
                "gold_paper_ids": q_item["paper_id"],
                "retrieved_count": len(retrieved_ids),
                "top5_retrieved": retrieved_ids[:5],
                "recall_at_k": eval_res["recall_at_k"],
                "hit_at_k": eval_res["hit_at_k"],
                "rr_at_10": eval_res["rr_at_10"],
                "timings_ms": resp.timings_ms,
            }
            if idx % 25 == 0 or idx == total:
                _atomic_write_json(
                    self.evaluation_checkpoint_path,
                    [records_by_qid[k] for k in sorted(records_by_qid)],
                )
                if on_progress is not None:
                    on_progress(len(records_by_qid), total)

        return [records_by_qid[int(q["query_id"])] for q in target_queries]

    def execute(
        self,
        *,
        stage: str = "all",
        max_papers: int = 10_000,
        max_queries: int | None = None,
        force_golden_refresh: bool = False,
        on_ingest_progress: Callable[[int, int, int, float], None] | None = None,
        on_eval_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Run full or staged Priority 1 LitSearch benchmark and write evaluation_report.json."""
        before_storage = self._capture_storage_snapshot()
        queries = self.initialize_golden_dataset(force=force_golden_refresh)

        ingestion_summary: dict[str, Any] = {}
        if stage in ("all", "ingest"):
            ingestion_summary = self.ingest_corpus_subset(
                queries=queries,
                max_papers=max_papers,
                on_progress=on_ingest_progress,
            )

        query_records: list[dict[str, Any]] = []
        retrieval_summary: dict[str, Any] = {}
        if stage in ("all", "evaluate"):
            query_records = self.evaluate_recall(
                queries=queries,
                max_queries=max_queries,
                on_progress=on_eval_progress,
            )
            retrieval_summary = self._metrics.aggregate_results(query_records)

        after_storage = self._capture_storage_snapshot()
        storage_optimization = self._compute_storage_summary(before_storage, after_storage)

        report = {
            "benchmark": "princeton-nlp/LitSearch",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "golden_dataset_path": str(self.golden_dataset_path),
            "golden_queries_total": len(queries),
            "ingestion": ingestion_summary,
            "retrieval": retrieval_summary,
            "storage": {
                "before": before_storage,
                "after": after_storage,
                "optimization_metrics": storage_optimization,
            },
        }
        _atomic_write_json(self.evaluation_report_path, report)
        return report

    def _compute_storage_summary(
        self, before: dict[str, Any], after: dict[str, Any]
    ) -> dict[str, Any]:
        lake = after.get("parquet_lake_bucket", {})
        pg = after.get("pgvector_store", {})
        raw = after.get("raw_pdf_bucket", {})
        pq_count = int(lake.get("object_count", 0) or 0)
        pq_bytes = int(lake.get("bytes", 0) or 0)
        pg_rows = int(pg.get("embeddings_rows", 0) or 0)
        pg_bytes = int(pg.get("total_bytes", 0) or 0)
        before_pq = int(before.get("parquet_lake_bucket", {}).get("bytes", 0) or 0)
        before_pg = int(before.get("pgvector_store", {}).get("total_bytes", 0) or 0)
        before_raw = int(before.get("raw_pdf_bucket", {}).get("bytes", 0) or 0)
        after_raw = int(raw.get("bytes", 0) or 0)

        burn_mode_bytes = pq_bytes + pg_bytes
        bytes_per_paper = round(burn_mode_bytes / pg_rows, 2) if pg_rows > 0 else 0.0
        return {
            "parquet_object_count": pq_count,
            "pgvector_embeddings_rows": pg_rows,
            "raw_pdf_added_bytes": max(0, after_raw - before_raw),
            "parquet_added_bytes": max(0, pq_bytes - before_pq),
            "pgvector_added_bytes": max(0, pg_bytes - before_pg),
            "burn_mode_total_bytes": burn_mode_bytes,
            "burn_mode_bytes_per_paper": bytes_per_paper,
            "burn_mode_kb_per_paper": round(bytes_per_paper / 1024.0, 2),
        }
