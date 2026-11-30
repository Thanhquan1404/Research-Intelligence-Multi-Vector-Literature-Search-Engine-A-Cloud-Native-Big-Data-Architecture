"""Application use case orchestrating Priority Plan 2 scaling from 10,000 to 100,000 papers."""

from __future__ import annotations

import concurrent.futures
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import threading
import time
from typing import Any, Callable

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.application.use_cases.run_litsearch_benchmark_use_case import (
    RunLitSearchBenchmarkUseCase,
)
from src.domain.entities.arxiv_100k_scale_entities import ScalePreflightResult
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)
from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.domain.ports.parquet_data_lake_storage_port import ParquetDataLakeStoragePort
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)
from src.domain.ports.postgres_storage_telemetry_port import PostgresStorageTelemetryPort
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.ports.vm_disk_capacity_probe_port import VmDiskCapacityProbePort
from src.domain.services.arxiv_atom_metadata_structuring_service import (
    ArxivAtomMetadataStructuringService,
)
from src.domain.services.paper_embedding_aggregator import PaperEmbeddingAggregator
from src.domain.services.retrieval_recall_metrics_calculator import (
    RetrievalRecallMetricsCalculator,
)
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)

logger = logging.getLogger(__name__)

DEFAULT_ARXIV_SCALE_CATEGORIES: tuple[str, ...] = (
    "cs.AI",
    "cs.LG",
    "cs.CL",
    "cs.CV",
    "cs.IR",
    "cs.NE",
    "cs.RO",
    "cs.CR",
    "cs.DB",
    "cs.SE",
    "cs.SI",
    "cs.HC",
    "stat.ML",
    "math.OC",
    "quant-ph",
)

DEFAULT_MIN_VM_FREE_BYTES = 10 * 1024 * 1024 * 1024  # 10 GiB minimum free before 100k run


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.tmp.{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def build_arxiv_quarterly_windows(
    start_year: int = 2026,
    end_year: int = 2018,
) -> list[tuple[str, str]]:
    """Build deterministic descending quarterly YYYYMMDDHHMM date slices."""
    quarter_bounds = (
        ("10010000", "12312359"),
        ("07010000", "09302359"),
        ("04010000", "06302359"),
        ("01010000", "03312359"),
    )
    windows: list[tuple[str, str]] = []
    for yr in range(start_year, end_year - 1, -1):
        for q_start, q_end in quarter_bounds:
            windows.append((f"{yr}{q_start}", f"{yr}{q_end}"))
    return windows


class RunArxiv100kScaleUseCase:
    """Orchestrates Priority Plan 2 scaling from 11,000 to 100,000 indexed papers."""

    def __init__(
        self,
        *,
        litsearch_use_case: RunLitSearchBenchmarkUseCase,
        arxiv_api: ArxivApiPort,
        embedding_port: SpecterModelEmbeddingPort,
        vector_repo: PaperVectorRepositoryPort,
        parquet_lake: ParquetDataLakeStoragePort,
        parquet_serializer: HierarchicalPaperParquetSerializerPort,
        search_handler: MultiVectorSearchHandler,
        readiness_prober: PipelineStageReadinessProberPort,
        vm_disk_probe: VmDiskCapacityProbePort,
        atom_structurer: ArxivAtomMetadataStructuringService | None = None,
        minio_telemetry: MinioStorageTelemetryPort | None = None,
        postgres_telemetry: PostgresStorageTelemetryPort | None = None,
        metrics_calculator: RetrievalRecallMetricsCalculator | None = None,
        parquet_lake_bucket: str = "arxiv-parquet-lake",
        raw_pdf_bucket: str = "raw-arxiv-pdfs",
        arxiv_100k_dir: Path | str = "benchmark/ArXiv100k",
        litsearch_dir: Path | str = "benchmark/LitSearch",
        batch_size: int = 32,
        upload_workers: int = 8,
        min_vm_free_bytes: int = DEFAULT_MIN_VM_FREE_BYTES,
        categories: tuple[str, ...] = DEFAULT_ARXIV_SCALE_CATEGORIES,
    ) -> None:
        self._litsearch = litsearch_use_case
        self._arxiv_api = arxiv_api
        self._embedding = embedding_port
        self._vector_repo = vector_repo
        self._parquet_lake = parquet_lake
        self._parquet_serializer = parquet_serializer
        self._search_handler = search_handler
        self._readiness = readiness_prober
        self._vm_disk = vm_disk_probe
        self._structurer = atom_structurer or ArxivAtomMetadataStructuringService()
        self._minio_tel = minio_telemetry
        self._pg_tel = postgres_telemetry
        self._metrics = metrics_calculator or RetrievalRecallMetricsCalculator()
        self._parquet_bucket = parquet_lake_bucket
        self._raw_bucket = raw_pdf_bucket
        self._dir = Path(arxiv_100k_dir)
        self._litsearch_dir = Path(litsearch_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._batch_size = max(1, batch_size)
        self._upload_workers = max(1, upload_workers)
        self._min_vm_free_bytes = max(0, int(min_vm_free_bytes))
        self._categories = categories

        dim = (
            embedding_port.get_embedding_dimension()
            if hasattr(embedding_port, "get_embedding_dimension")
            else 768
        )
        self._vector_gate = VectorMathematicalIntegrityGate(expected_dimension=dim)
        self._aggregator = PaperEmbeddingAggregator(alpha=0.6, integrity_gate=self._vector_gate)

    @property
    def checkpoint_path(self) -> Path:
        return self._dir / "ingestion_checkpoint.json"

    @property
    def golden_dataset_path(self) -> Path:
        return self._dir / "golden_dataset.json"

    @property
    def candidate_pool_path(self) -> Path:
        return self._dir / "candidate_papers_pool.json"

    @property
    def custom_eval_report_path(self) -> Path:
        return self._dir / "evaluation_report.json"

    def run_preflight(self) -> ScalePreflightResult:
        """Verify 5 pipeline nodes, VM disk headroom >= required threshold, and live parity."""
        readiness = self._readiness.probe_all_stages()
        vm_snap = self._vm_disk.probe_disk_and_swap()

        pg_rows = 0
        pq_objs = 0
        raw_objs = 0
        if self._pg_tel is not None:
            pg_summary = self._pg_tel.get_pgvector_domain_summary()
            pg_rows = int(pg_summary.get("embeddings_rows") or 0)
        if self._minio_tel is not None:
            pq_objs = int(self._minio_tel.get_bucket_telemetry(self._parquet_bucket).get("object_count") or 0)
            raw_objs = int(self._minio_tel.get_bucket_telemetry(self._raw_bucket).get("object_count") or 0)

        reasons: list[str] = []
        if not readiness.is_ready:
            down = [f"{s.stage_id}:{s.status}" for s in readiness.stages if s.status == "DOWN"]
            reasons.append(f"Cluster stages not ready: {', '.join(down)}")

        if vm_snap.free_bytes is None:
            reasons.append(vm_snap.error_message or "Unable to read Node B VM disk free space.")
        elif vm_snap.free_bytes < self._min_vm_free_bytes:
            free_gb = vm_snap.free_bytes / (1024**3)
            req_gb = self._min_vm_free_bytes / (1024**3)
            reasons.append(
                f"Ubuntu VM '/' free space is {free_gb:.2f} GiB (< {req_gb:.2f} GiB required). "
                "Expand UTM disk/LVM and add 2 GB swap before starting 100k ingestion."
            )

        if vm_snap.swap_total_mb is not None and vm_snap.swap_total_mb == 0:
            reasons.append(
                "Ubuntu VM swap_total_mb is 0 MB; recommend adding a 2 GB swapfile to guard 100k HNSW builds."
            )

        hard_blockers = [r for r in reasons if "swap_total_mb is 0" not in r]
        return ScalePreflightResult(
            passed=len(hard_blockers) == 0,
            vm_disk=vm_snap,
            required_free_bytes=self._min_vm_free_bytes,
            existing_pgvector_rows=pg_rows,
            existing_parquet_objects=pq_objs,
            existing_raw_pdf_objects=raw_objs,
            stages_ready=readiness.is_ready,
            reasons=reasons,
        )

    def _capture_storage_snapshot(self) -> dict[str, Any]:
        snap: dict[str, Any] = {"captured_at_utc": datetime.now(timezone.utc).isoformat()}
        if self._minio_tel is not None:
            snap["raw_pdf_bucket"] = self._minio_tel.get_bucket_telemetry(self._raw_bucket)
            snap["parquet_lake_bucket"] = self._minio_tel.get_bucket_telemetry(self._parquet_bucket)
        if self._pg_tel is not None:
            snap["pgvector_store"] = self._pg_tel.get_pgvector_domain_summary()
        return snap

    def run_litsearch_full(
        self,
        *,
        on_progress: Callable[[int, int, int, float], None] | None = None,
    ) -> dict[str, Any]:
        """Stage 1: Exhaust all 64,183 princeton-nlp/LitSearch corpus_clean docs."""
        queries = self._litsearch.initialize_golden_dataset(force=False)
        return self._litsearch.ingest_corpus_subset(
            queries=queries,
            max_papers=64_183,
            on_progress=on_progress,
        )

    def _process_atom_batch(
        self,
        batch_papers: list[PaperMetadata],
    ) -> tuple[int, int, list[dict[str, str]]]:
        """Structure Parquet, upload in parallel, embed via SPECTER2, and upsert PgVector."""
        prepared: list[tuple[PaperMetadata, dict[str, Any], str, str]] = []
        for paper in batch_papers:
            doc, clean_abs = self._structurer.build_structured_document(paper)
            clean_title = doc["title"]
            prompt = (f"{clean_title} [SEP] {clean_abs}" if clean_abs else clean_title)[:4000]
            prepared.append((paper, doc, clean_abs, prompt))

        def _upload_one(item: tuple[PaperMetadata, dict[str, Any], str, str]) -> None:
            paper, doc, _, _ = item
            pq_bytes = self._parquet_serializer.serialize_document(doc)
            cat = doc["primary_category"]
            self._parquet_lake.store_parquet(
                self._parquet_bucket,
                f"category={cat}/{paper.arxiv_id}.parquet",
                pq_bytes,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=self._upload_workers) as pool:
            list(pool.map(_upload_one, prepared))

        prompts = [p[3] for p in prepared]
        vectors = self._embedding.embed_texts(prompts)

        records: list[PaperVectorRecord] = []
        pool_entries: list[dict[str, str]] = []
        skipped = 0
        for (paper, doc, clean_abs, _), abs_vec in zip(prepared, vectors):
            try:
                rec = self._aggregator.aggregate(
                    arxiv_id=paper.arxiv_id,
                    title=doc["title"],
                    primary_category=doc["primary_category"],
                    abstract_vector=abs_vec,
                    chunks=[],
                    abstract_text=clean_abs,
                )
                records.append(rec)
                pool_entries.append(
                    {
                        "paper_id": paper.arxiv_id,
                        "title": doc["title"],
                        "primary_category": doc["primary_category"],
                        "abstract_snippet": clean_abs[:320],
                    }
                )
            except Exception as exc:
                logger.warning("Skipping arXiv Atom paper %s: %s", paper.arxiv_id, exc)
                skipped += 1

        if hasattr(self._vector_repo, "save_paper_vectors_batch"):
            written = self._vector_repo.save_paper_vectors_batch(records)
        else:
            for rec in records:
                self._vector_repo.save_paper_vector(rec)
            written = len(records)

        return written, skipped, pool_entries

    def run_arxiv_atom_ingestion(
        self,
        *,
        target_total: int = 100_000,
        page_size: int = 200,
        max_pages_per_window: int = 10,
        on_progress: Callable[[int, int, int, float], None] | None = None,
    ) -> dict[str, Any]:
        """Stage 2: Stream date-windowed arXiv Atom metadata up to target_total indexed papers."""
        t0 = time.perf_counter()
        existing_ids: set[str] = set()
        if hasattr(self._vector_repo, "list_existing_arxiv_ids"):
            existing_ids = set(self._vector_repo.list_existing_arxiv_ids())

        start_count = len(existing_ids)
        needed = max(0, target_total - start_count)
        if needed == 0:
            return {
                "target_total": target_total,
                "existing_at_start": start_count,
                "ingested_new_papers": 0,
                "final_total_indexed": start_count,
                "completed": True,
            }

        windows = build_arxiv_quarterly_windows()
        resume_cat_idx = 0
        resume_win_idx = 0
        if self.checkpoint_path.exists():
            try:
                ckpt = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
                resume_cat_idx = int(ckpt.get("cat_idx", 0))
                resume_win_idx = int(ckpt.get("win_idx", 0))
            except Exception:
                pass

        pool_samples: list[dict[str, str]] = []
        if self.candidate_pool_path.exists():
            try:
                loaded_pool = json.loads(self.candidate_pool_path.read_text(encoding="utf-8"))
                if isinstance(loaded_pool, list):
                    pool_samples = loaded_pool[:300]
            except Exception:
                pool_samples = []

        pending_batch: list[PaperMetadata] = []
        ingested_now = 0
        skipped_now = 0

        for cat_idx, category in enumerate(self._categories):
            if cat_idx < resume_cat_idx:
                continue
            win_start = resume_win_idx if cat_idx == resume_cat_idx else 0
            for win_idx in range(win_start, len(windows)):
                if len(existing_ids) >= target_total:
                    break
                start_date, end_date = windows[win_idx]
                for page in range(max_pages_per_window):
                    if len(existing_ids) + len(pending_batch) >= target_total:
                        break
                    offset = page * page_size
                    batch = self._arxiv_api.discover_by_category_window(
                        category=category,
                        start_date=start_date,
                        end_date=end_date,
                        max_results=page_size,
                        start=offset,
                    )
                    if not batch:
                        break
                    for paper in batch:
                        if paper.arxiv_id in existing_ids:
                            continue
                        if any(p.arxiv_id == paper.arxiv_id for p in pending_batch):
                            continue
                        if len((paper.abstract or "").strip()) < 80:
                            skipped_now += 1
                            continue
                        pending_batch.append(paper)
                        if len(pending_batch) >= self._batch_size or (
                            len(existing_ids) + len(pending_batch) >= target_total
                        ):
                            written, skp, entries = self._process_atom_batch(pending_batch)
                            ingested_now += written
                            skipped_now += skp
                            existing_ids.update(ent["paper_id"] for ent in entries)
                            pending_batch.clear()

                            for ent in entries:
                                if len(pool_samples) < 300:
                                    pool_samples.append(ent)

                            elapsed = time.perf_counter() - t0
                            rate = ingested_now / elapsed if elapsed > 0 else 0.0
                            _atomic_write_json(
                                self.checkpoint_path,
                                {
                                    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                                    "target_total": target_total,
                                    "current_total_indexed": len(existing_ids),
                                    "ingested_this_run": ingested_now,
                                    "skipped_this_run": skipped_now,
                                    "cat_idx": cat_idx,
                                    "win_idx": win_idx,
                                    "category": category,
                                    "window": [start_date, end_date],
                                    "elapsed_seconds": round(elapsed, 2),
                                },
                            )
                            if pool_samples:
                                _atomic_write_json(self.candidate_pool_path, pool_samples)
                            if on_progress is not None:
                                on_progress(len(existing_ids), target_total, ingested_now, rate)
                            if len(existing_ids) >= target_total:
                                break
                    if len(batch) < page_size:
                        break
            if len(existing_ids) >= target_total:
                break

        if pending_batch and len(existing_ids) < target_total:
            remaining_cap = target_total - len(existing_ids)
            written, skp, entries = self._process_atom_batch(pending_batch[:remaining_cap])
            ingested_now += written
            skipped_now += skp
            existing_ids.update(ent["paper_id"] for ent in entries)
            for ent in entries:
                if len(pool_samples) < 300:
                    pool_samples.append(ent)
            if pool_samples:
                _atomic_write_json(self.candidate_pool_path, pool_samples)

        elapsed = round(time.perf_counter() - t0, 3)
        summary = {
            "target_total": target_total,
            "existing_at_start": start_count,
            "ingested_new_papers": ingested_now,
            "skipped_papers": skipped_now,
            "final_total_indexed": len(existing_ids),
            "duration_seconds": elapsed,
            "throughput_papers_per_sec": round(ingested_now / elapsed, 3) if elapsed > 0 else 0.0,
            "completed": len(existing_ids) >= target_total,
        }
        _atomic_write_json(self.checkpoint_path, summary)
        return summary

    def scaffold_manual_golden_template(self, *, template_count: int = 100) -> Path:
        """Generate benchmark/ArXiv100k/golden_dataset.json ready for 100-1,000 manual queries."""
        if self.golden_dataset_path.exists():
            existing = json.loads(self.golden_dataset_path.read_text(encoding="utf-8"))
            if isinstance(existing, list) and any(str(item.get("query") or "").strip() for item in existing):
                return self.golden_dataset_path

        pool: list[dict[str, str]] = []
        if self.candidate_pool_path.exists():
            try:
                loaded = json.loads(self.candidate_pool_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    pool = loaded
            except Exception:
                pool = []

        rows: list[dict[str, Any]] = []
        for idx in range(template_count):
            sample = pool[idx] if idx < len(pool) else None
            rows.append(
                {
                    "query_id": idx,
                    "query": "",
                    "paper_id": [sample["paper_id"]] if sample else [],
                    "query_set": "manual_arxiv_100k",
                    "suggested_reference_title": sample["title"] if sample else "",
                    "suggested_category": sample["primary_category"] if sample else "",
                }
            )
        _atomic_write_json(self.golden_dataset_path, rows)
        return self.golden_dataset_path

    def _evaluate_query_set(
        self,
        *,
        queries: list[dict[str, Any]],
        checkpoint_path: Path,
        report_path: Path,
        benchmark_label: str,
        dataset_path: Path,
        max_queries: int | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Run isolated Recall@5/10/25/50/100 + latency evaluation using its own checkpoint."""
        before_storage = self._capture_storage_snapshot()
        target_queries = queries[:max_queries] if max_queries else queries
        records_by_qid: dict[int, dict[str, Any]] = {}

        if checkpoint_path.exists():
            try:
                saved = json.loads(checkpoint_path.read_text(encoding="utf-8"))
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
                MultiVectorSearchRequestDTO(query=str(q_item["query"]), top_k=100, force_high_load=False)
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
                    checkpoint_path,
                    [records_by_qid[k] for k in sorted(records_by_qid)],
                )
                if on_progress is not None:
                    on_progress(len(records_by_qid), total)

        records = [records_by_qid[int(q["query_id"])] for q in target_queries]
        retrieval_summary = self._metrics.aggregate_results(records)
        after_storage = self._capture_storage_snapshot()

        report = {
            "benchmark": benchmark_label,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "golden_dataset_path": str(dataset_path),
            "golden_queries_total": len(target_queries),
            "retrieval": retrieval_summary,
            "storage": {"before": before_storage, "after": after_storage},
        }
        _atomic_write_json(report_path, report)
        return report

    def evaluate_litsearch_at_scale(
        self,
        *,
        scale_tag: str,
        max_queries: int | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Re-evaluate the 597 LitSearch golden queries cleanly using scale-tagged checkpoints."""
        queries = self._litsearch.initialize_golden_dataset(force=False)
        return self._evaluate_query_set(
            queries=queries,
            checkpoint_path=self._litsearch_dir / f"evaluation_checkpoint_{scale_tag}.json",
            report_path=self._litsearch_dir / f"evaluation_report_{scale_tag}.json",
            benchmark_label=f"princeton-nlp/LitSearch@{scale_tag}",
            dataset_path=self._litsearch.golden_dataset_path,
            max_queries=max_queries,
            on_progress=on_progress,
        )

    def evaluate_custom_golden(
        self,
        *,
        max_queries: int | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any] | None:
        """Evaluate user-authored queries in benchmark/ArXiv100k/golden_dataset.json if populated."""
        if not self.golden_dataset_path.exists():
            return None
        loaded = json.loads(self.golden_dataset_path.read_text(encoding="utf-8"))
        populated = [
            q for q in loaded
            if isinstance(q, dict) and str(q.get("query") or "").strip() and (q.get("paper_id") or [])
        ]
        if not populated:
            return None
        return self._evaluate_query_set(
            queries=populated,
            checkpoint_path=self._dir / "evaluation_checkpoint.json",
            report_path=self.custom_eval_report_path,
            benchmark_label="ArXiv100k/ManualGolden",
            dataset_path=self.golden_dataset_path,
            max_queries=max_queries,
            on_progress=on_progress,
        )

    def execute(
        self,
        *,
        stage: str = "all",
        target_total: int = 100_000,
        max_queries: int | None = None,
        bypass_disk_gate: bool = False,
        on_ingest_progress: Callable[[int, int, int, float], None] | None = None,
        on_eval_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, Any]:
        """Execute preflight, staged 100k ingestion, template scaffolding, and evaluation."""
        preflight = self.run_preflight()
        if stage == "preflight":
            return {"stage": "preflight", "preflight": preflight}

        if stage in ("all", "litsearch-full", "arxiv-atom") and not preflight.passed and not bypass_disk_gate:
            raise RuntimeError(
                "Pre-flight gate failed: " + "; ".join(preflight.reasons)
            )

        out: dict[str, Any] = {"stage": stage, "preflight": preflight}
        if stage in ("all", "litsearch-full"):
            out["litsearch_ingestion"] = self.run_litsearch_full(on_progress=on_ingest_progress)
            out["litsearch_eval_65k"] = self.evaluate_litsearch_at_scale(
                scale_tag="65k",
                max_queries=max_queries,
                on_progress=on_eval_progress,
            )

        if stage in ("all", "arxiv-atom"):
            out["arxiv_atom_ingestion"] = self.run_arxiv_atom_ingestion(
                target_total=target_total,
                on_progress=on_ingest_progress,
            )

        if stage in ("all", "scaffold-golden"):
            out["golden_template_path"] = str(self.scaffold_manual_golden_template())

        if stage in ("all", "evaluate"):
            out["litsearch_eval_100k"] = self.evaluate_litsearch_at_scale(
                scale_tag="100k",
                max_queries=max_queries,
                on_progress=on_eval_progress,
            )
            out["custom_golden_eval"] = self.evaluate_custom_golden(
                max_queries=max_queries,
                on_progress=on_eval_progress,
            )

        return out
