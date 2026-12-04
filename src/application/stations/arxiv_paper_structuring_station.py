"""Pipeline Station 3: Parses PDFs, builds IMRaD trees, evaluates quality gates, and saves JSON/Parquet."""

from __future__ import annotations

import concurrent.futures
import tempfile
import time
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from src.application.stations.pipeline_station_protocol import StationResult
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.entities.paper_quality_gate_result import QualityGateResult
from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.arxiv_pdf_extractor_port import PdfExtractorPort
from src.domain.ports.dead_letter_queue_port import (
    DeadLetterQueuePort,
    NullDeadLetterQueue,
)
from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)
from src.domain.ports.parquet_data_lake_storage_port import (
    NullParquetDataLakeStorage,
    ParquetDataLakeStoragePort,
)
from src.domain.ports.pipeline_telemetry_event_emitter_port import (
    EventEmitterPort,
    NullEventEmitter,
)
from src.domain.ports.rejected_paper_registry_port import (
    NullRejectedPaperRegistry,
    RejectedPaperRegistryPort,
)
from src.domain.ports.streaming_event_producer_port import (
    NullStreamingEventProducer,
    StreamingEventProducerPort,
)
from src.domain.ports.transient_blob_storage_port import (
    NullTransientBlobStorage,
    TransientBlobStoragePort,
)
from src.domain.repositories.arxiv_paper_repository_port import DocumentRepositoryPort
from src.domain.services.arxiv_quality_gate_evaluator import (
    apply_post_filters,
    evaluate_quality,
    make_gate_result,
)
from src.domain.services.arxiv_section_tree_builder import (
    build_arxiv_json,
    extract_abstract_from_pdf_text,
    extract_references_raw,
    walk_sections,
)
from src.domain.services.imrad_section_role_classifier import (
    SectionRoleMapper,
    partition_sections,
    resolve_tree,
)


class ArxivPaperStructuringStation:
    """Station structuring downloaded PDFs into IMRaD JSON trees and quality gates."""

    def __init__(
        self,
        repo: DocumentRepositoryPort,
        extractor: PdfExtractorPort,
        api: ArxivApiPort | None = None,
        emitter: EventEmitterPort | None = None,
        mapper: SectionRoleMapper | None = None,
        min_total_chars: int = 1000,
        min_abstract_chars: int = 100,
        max_unknown_sections: int = 5,
        pdf_url_template: str = "https://arxiv.org/pdf/{id}.pdf",
        reprocess_only: bool = False,
        on_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
        producer: StreamingEventProducerPort | None = None,
        blob_storage: TransientBlobStoragePort | None = None,
        parquet_lake: ParquetDataLakeStoragePort | None = None,
        parquet_serializer: HierarchicalPaperParquetSerializerPort | None = None,
        dlq: DeadLetterQueuePort | None = None,
        raw_staging_bucket: str = "raw-arxiv-pdfs",
        parquet_lake_bucket: str = "arxiv-parquet-lake",
        json_extracted_topic: str = "json-extracted",
        allow_overwrite_existing: bool = False,
        burn_raw_after_structuring: bool = True,
        rejected_registry: RejectedPaperRegistryPort | None = None,
    ) -> None:
        self._repo = repo
        self._extractor = extractor
        self._api = api
        self._emitter = emitter or NullEventEmitter()
        self._mapper = mapper or SectionRoleMapper()
        self._min_total_chars = min_total_chars
        self._min_abstract_chars = min_abstract_chars
        self._max_unknown_sections = max_unknown_sections
        self._pdf_template = pdf_url_template
        self._reprocess_only = reprocess_only
        self._on_progress = on_progress
        self._producer = producer or NullStreamingEventProducer()
        self._blob_storage = blob_storage or NullTransientBlobStorage()
        self._parquet_lake = parquet_lake or NullParquetDataLakeStorage()
        self._parquet_serializer = parquet_serializer
        self._dlq = dlq or NullDeadLetterQueue()
        self._raw_staging_bucket = raw_staging_bucket
        self._parquet_lake_bucket = parquet_lake_bucket
        self._json_extracted_topic = json_extracted_topic
        self._allow_overwrite_existing = allow_overwrite_existing
        self._burn_raw_after_structuring = burn_raw_after_structuring
        self._rejected_registry = rejected_registry or NullRejectedPaperRegistry()

    @property
    def station_name(self) -> str:
        return "structuring"

    def _metadata_from_v03(self, arxiv_id: str) -> PaperMetadata | None:
        old = self._repo.load_v03_document(arxiv_id)
        if not old:
            return None
        fm = old.get("front_matter") or {}
        authors = [
            a.get("name", "")
            for a in fm.get("authors", [])
            if isinstance(a, dict) and a.get("name")
        ]
        abstract_node = fm.get("abstract") or {}
        abstract = (
            abstract_node.get("knowledge", "")
            if isinstance(abstract_node, dict)
            else ""
        )
        title = fm.get("title", "")
        primary_category = fm.get("primary_category", "")
        if not (title or authors or abstract):
            return None
        return PaperMetadata(
            arxiv_id=arxiv_id,
            title=title,
            abstract=abstract,
            authors=authors,
            primary_category=primary_category,
            all_categories=[primary_category] if primary_category else [],
            document_url=self._pdf_template.format(id=arxiv_id),
        )

    def _resolve_metadata_map(
        self,
        paper_ids: list[str],
        *,
        use_cached_v03: bool = False,
        allow_api: bool = True,
    ) -> dict[str, PaperMetadata]:
        meta_map: dict[str, PaperMetadata] = {}

        discovered = {p.arxiv_id: p for p in self._repo.load_discovered_papers()}
        for aid in paper_ids:
            if aid in discovered:
                meta_map[aid] = discovered[aid]

        missing = [aid for aid in paper_ids if aid not in meta_map]
        if use_cached_v03 and missing:
            for aid in missing:
                pm = self._metadata_from_v03(aid)
                if pm:
                    meta_map[aid] = pm

        missing = [aid for aid in paper_ids if aid not in meta_map]
        if allow_api and missing and self._api is not None:
            fetched = self._api.fetch_metadata_batch(missing)
            for aid, paper in fetched.items():
                meta_map[aid] = paper

        return meta_map

    def process_one(
        self,
        entry: IngestRecord,
        meta: PaperMetadata | None,
        *,
        fallback_title: str = "",
    ) -> dict[str, Any]:
        """Process a single arXiv PDF entry into v0.3.json + quality_gate.json and Parquet lake."""
        started = time.monotonic()
        aid = entry.native_id
        doc_id = f"arxiv_{aid}"
        title_hint = (meta.title if meta else "") or fallback_title
        raw_s3_key = f"raw/{aid}.pdf"
        category = (meta.primary_category if meta else "") or "general"
        parquet_key = f"category={category}/{aid}.parquet"

        result: dict[str, Any] = {
            "doc_id": doc_id,
            "arxiv_id": aid,
            "title": title_hint,
            "status": "quarantined",
            "reasons": [],
        }

        self._emitter.emit("paper.discovered", doc_id=doc_id, title=title_hint)

        # Idempotency check: Skip if already exists in Parquet lake and overwrite not requested
        if (
            not self._allow_overwrite_existing
            and self._parquet_lake.parquet_exists(self._parquet_lake_bucket, parquet_key)
        ):
            if self._burn_raw_after_structuring:
                self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            result["status"] = "cached"
            result["reasons"] = ["ALREADY_EXISTS_IN_DATA_LAKE_SKIPPED"]
            return result

        if entry.error:
            reasons = [f"INGEST_FAILED: {entry.error}"]
            result["reasons"] = reasons
            gate = make_gate_result("quarantined", reasons)
            self._repo.save_paper_output(aid, None, gate)
            # Drop and Burn raw PDF & route to DLQ
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            self._dlq.route_failure(
                native_id=aid,
                stage="ingest",
                error_type="IngestFailure",
                error_message=entry.error,
                failed_payload={"native_id": aid, "title": title_hint},
                raw_pdf_burned=True,
            )
            self._emitter.emit(
                "paper.completed",
                doc_id=doc_id,
                status="quarantined",
                reasons=reasons,
                duration_s=round(time.monotonic() - started, 3),
            )
            return result

        pdf_path = self._repo.find_raw_pdf(aid, entry.raw_path)
        temp_file_created = False
        if (pdf_path is None or not pdf_path.exists()) and self._blob_storage.blob_exists(
            self._raw_staging_bucket, raw_s3_key
        ):
            # Fetch from MinIO staging to temporary local file
            pdf_bytes = self._blob_storage.get_blob_bytes(self._raw_staging_bucket, raw_s3_key)
            if pdf_bytes:
                tf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                tf.write(pdf_bytes)
                tf.close()
                pdf_path = Path(tf.name)
                temp_file_created = True

        if pdf_path is None or not pdf_path.exists():
            reasons = ["PDF_MISSING"]
            result["reasons"] = reasons
            gate = make_gate_result("quarantined", reasons)
            self._repo.save_paper_output(aid, None, gate)
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            self._dlq.route_failure(
                native_id=aid,
                stage="structuring",
                error_type="PdfMissingError",
                error_message="PDF not found locally or in MinIO staging",
                failed_payload={"native_id": aid, "title": title_hint},
                raw_pdf_burned=True,
            )
            self._emitter.emit(
                "paper.completed",
                doc_id=doc_id,
                status="quarantined",
                reasons=reasons,
                duration_s=round(time.monotonic() - started, 3),
            )
            return result

        try:
            sections, full_text = self._extractor.extract_sections(pdf_path)
        except Exception as exc:
            reasons = [f"PDF_PARSE_ERROR: {type(exc).__name__}: {exc}"]
            result["reasons"] = reasons
            gate = make_gate_result("quarantined", reasons)
            self._repo.save_paper_output(aid, None, gate)
            # Immediate Drop-and-Burn on failure & DLQ route
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            self._dlq.route_failure(
                native_id=aid,
                stage="extraction",
                error_type=type(exc).__name__,
                error_message=str(exc),
                failed_payload={"native_id": aid, "title": title_hint},
                traceback_str=traceback.format_exc(),
                raw_pdf_burned=True,
            )
            self._emitter.emit(
                "paper.completed",
                doc_id=doc_id,
                status="quarantined",
                reasons=reasons,
                duration_s=round(time.monotonic() - started, 3),
            )
            return result
        finally:
            should_burn_local = self._burn_raw_after_structuring and not isinstance(
                self._blob_storage, NullTransientBlobStorage
            )
            if (temp_file_created or should_burn_local) and pdf_path and pdf_path.exists():
                pdf_path.unlink(missing_ok=True)

        self._emitter.emit(
            "paper.fetch.completed",
            doc_id=doc_id,
            chars=len(full_text),
            status="ok",
        )

        body_sections, refs_from_tree = partition_sections(sections, self._mapper)
        references_raw = refs_from_tree or extract_references_raw(full_text)
        self._emitter.emit(
            "paper.sections.extracted",
            doc_id=doc_id,
            count=len(body_sections),
            body_chars=sum(len(s.content) for s in body_sections),
        )

        try:
            abstract_final = (
                (meta.abstract.strip() if meta else "")
                or extract_abstract_from_pdf_text(full_text)
            )
            title_final = title_hint.strip() or "Untitled"
            doc = build_arxiv_json(
                doc_id=doc_id,
                title=title_final,
                authors=meta.authors if meta else [],
                abstract=abstract_final,
                primary_category=meta.primary_category if meta else "",
                sections=body_sections,
                references_raw=references_raw,
            )
            resolve_tree(doc["body"], self._mapper)
            n_abs, n_garb = apply_post_filters(doc)
            gate = evaluate_quality(
                doc,
                body_sections,
                full_text,
                min_total_chars=self._min_total_chars,
                min_abstract_chars=self._min_abstract_chars,
                max_unknown_sections=self._max_unknown_sections,
            )
            doc["quality_gate"] = gate.to_dict()
        except Exception as exc:
            tb = traceback.format_exc(limit=2)
            reasons = [f"TREE_BUILD_FAILED: {type(exc).__name__}: {exc}"]
            result["reasons"] = reasons
            gate = make_gate_result("quarantined", reasons, traceback=tb)
            self._repo.save_paper_output(aid, None, gate)
            # Immediate Drop-and-Burn on failure & DLQ route
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            self._dlq.route_failure(
                native_id=aid,
                stage="tree_build",
                error_type=type(exc).__name__,
                error_message=str(exc),
                failed_payload={"native_id": aid, "title": title_hint},
                traceback_str=tb,
                raw_pdf_burned=True,
            )
            self._emitter.emit(
                "paper.completed",
                doc_id=doc_id,
                status="quarantined",
                reasons=reasons,
                duration_s=round(time.monotonic() - started, 3),
            )
            return result

        self._emitter.emit(
            "paper.gate.evaluated",
            doc_id=doc_id,
            status=gate.status,
            reasons=gate.validation_reasons,
        )
        self._repo.save_paper_output(aid, doc, gate)

        if gate.status == "quarantined":
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
            self._parquet_lake.delete_parquet(self._parquet_lake_bucket, parquet_key)
            self._rejected_registry.mark_rejected(
                aid, "; ".join(gate.validation_reasons) or "STRUCTURING_QUARANTINED"
            )
            metrics = gate.metrics
            result.update(
                {
                    "title": title_final,
                    "status": gate.status,
                    "reasons": gate.validation_reasons,
                    "n_sections": metrics.get("body_sections", 0),
                    "total_chars": metrics.get("total_chars", 0),
                    "sections_by_group": metrics.get("sections_by_group", {}),
                    "imrad_compliant": metrics.get("imrad_compliant", False),
                    "post_filtered": {"abstract": n_abs, "garbage": n_garb},
                }
            )
            self._emitter.emit(
                "paper.completed",
                doc_id=doc_id,
                status=gate.status,
                reasons=gate.validation_reasons,
                duration_s=round(time.monotonic() - started, 3),
            )
            return result

        # Convert to Parquet and persist to MinIO Data Lake
        if self._parquet_serializer is not None:
            try:
                parquet_bytes = self._parquet_serializer.serialize_document(doc)
                self._parquet_lake.store_parquet(
                    self._parquet_lake_bucket, parquet_key, parquet_bytes
                )
            except Exception as p_exc:
                result["parquet_error"] = f"{type(p_exc).__name__}: {p_exc}"
                self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)
                self._dlq.route_failure(
                    native_id=aid,
                    stage="parquet_serialization",
                    error_type=type(p_exc).__name__,
                    error_message=str(p_exc),
                    failed_payload={"native_id": aid, "title": title_final},
                    raw_pdf_burned=True,
                )

        # 🔥 Optional DROP-AND-BURN: Delete raw PDF only when MINIO_BURN_RAW_AFTER_STRUCTURING=true
        if self._burn_raw_after_structuring:
            self._blob_storage.burn_blob(self._raw_staging_bucket, raw_s3_key)

        metrics = gate.metrics
        result.update(
            {
                "title": title_final,
                "status": gate.status,
                "reasons": gate.validation_reasons,
                "n_sections": metrics.get("body_sections", 0),
                "total_chars": metrics.get("total_chars", 0),
                "sections_by_group": metrics.get("sections_by_group", {}),
                "imrad_compliant": metrics.get("imrad_compliant", False),
                "post_filtered": {"abstract": n_abs, "garbage": n_garb},
            }
        )

        # Emit completion to Kafka json-extracted topic
        self._producer.publish(
            topic=self._json_extracted_topic,
            key=aid,
            event_type="paper.extracted_and_burned",
            payload={
                "arxiv_id": aid,
                "status": gate.status,
                "parquet_lake_key": parquet_key,
                "total_chars": metrics.get("total_chars", 0),
                "body_sections": metrics.get("body_sections", 0),
                "raw_pdf_burned": True,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
        self._producer.flush()

        self._emitter.emit(
            "paper.completed",
            doc_id=doc_id,
            status=gate.status,
            reasons=gate.validation_reasons,
            duration_s=round(time.monotonic() - started, 3),
        )
        return result

    def _run_batch(
        self,
        entries: list[tuple[IngestRecord, str]],
        meta_map: dict[str, PaperMetadata],
        *,
        on_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        self._emitter.emit("run.started", total=len(entries))
        try:
            total = len(entries)

            def _process_safe(item: tuple[IngestRecord, str]) -> dict[str, Any]:
                entry, fallback_title = item
                try:
                    return self.process_one(
                        entry,
                        meta_map.get(entry.native_id),
                        fallback_title=fallback_title,
                    )
                except Exception as exc:
                    err_reason = f"UNHANDLED_PAPER_ERROR: {type(exc).__name__}: {exc}"
                    self._blob_storage.burn_blob(
                        self._raw_staging_bucket, f"raw/{entry.native_id}.pdf"
                    )
                    self._rejected_registry.mark_rejected(entry.native_id, err_reason)
                    self._dlq.route_failure(
                        native_id=entry.native_id,
                        stage="structuring",
                        error_type=type(exc).__name__,
                        error_message=str(exc),
                        failed_payload={"native_id": entry.native_id, "title": fallback_title},
                        traceback_str=traceback.format_exc(limit=2),
                        raw_pdf_burned=True,
                    )
                    return {
                        "doc_id": f"arxiv_{entry.native_id}",
                        "arxiv_id": entry.native_id,
                        "title": fallback_title,
                        "status": "quarantined",
                        "reasons": [err_reason],
                    }

            if total > 1:
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    batch_results = list(pool.map(_process_safe, entries))
            else:
                batch_results = [_process_safe(item) for item in entries]

            for idx, res in enumerate(batch_results, start=1):
                results.append(res)
                if on_progress is not None:
                    on_progress(idx, total, res)

            counts = {"accepted": 0, "flagged": 0, "quarantined": 0}
            for r in results:
                status = r.get("status", "quarantined")
                counts[status] = counts.get(status, 0) + 1

            summary = {
                "processed_at": datetime.now(timezone.utc).isoformat(),
                "total": len(results),
                "counts": counts,
                "papers": results,
            }
            self._repo.save_batch_summary(summary, results)
            self._emitter.emit("run.completed", counts=counts, total=len(results))
            return summary
        finally:
            self._emitter.close()

    def process_from_access_log(
        self,
        *,
        on_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Process all arXiv entries recorded in access_log.json."""
        records = self._repo.load_access_log()
        if not records:
            return {"total": 0, "counts": {"accepted": 0, "flagged": 0, "quarantined": 0}, "papers": []}
        title_by_id = {
            p.arxiv_id: p.title for p in self._repo.load_discovered_papers()
        }
        meta_map = self._resolve_metadata_map(
            [r.native_id for r in records],
            use_cached_v03=False,
            allow_api=True,
        )
        entries = [(rec, title_by_id.get(rec.native_id, "")) for rec in records]
        return self._run_batch(entries, meta_map, on_progress=on_progress)

    def reprocess_all(
        self,
        *,
        fetch_missing_meta: bool = False,
        on_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
    ) -> tuple[dict[str, Any], list[str]]:
        """Re-parse paper directories from cached PDFs."""
        paper_dirs = self._repo.list_processed_paper_dirs()
        entries: list[tuple[IngestRecord, str]] = []
        skipped: list[str] = []

        for pdir in paper_dirs:
            aid = pdir.name
            pdf_path = self._repo.find_raw_pdf(aid)
            if pdf_path is None:
                skipped.append(aid)
                continue
            cached_meta = self._metadata_from_v03(aid)
            entries.append(
                (
                    IngestRecord(
                        native_id=aid,
                        document_url=self._pdf_template.format(id=aid),
                        status=200,
                        raw_path=str(pdf_path),
                        bytes_size=pdf_path.stat().st_size,
                    ),
                    cached_meta.title if cached_meta else "",
                )
            )

        if not entries:
            return (
                {"total": 0, "counts": {"accepted": 0, "flagged": 0, "quarantined": 0}, "papers": []},
                skipped,
            )

        meta_map = self._resolve_metadata_map(
            [rec.native_id for rec, _ in entries],
            use_cached_v03=True,
            allow_api=fetch_missing_meta,
        )
        return self._run_batch(entries, meta_map, on_progress=on_progress), skipped

    def execute(self) -> StationResult:
        """Execute structuring for cached PDFs or access_log entries."""
        if self._reprocess_only:
            summary, _ = self.reprocess_all(on_progress=self._on_progress)
        else:
            summary = self.process_from_access_log(on_progress=self._on_progress)

        counts = summary.get("counts", {})
        quarantined = counts.get("quarantined", 0)
        parquet_errors = [
            p.get("parquet_error")
            for p in summary.get("papers", [])
            if isinstance(p, dict) and p.get("parquet_error")
        ]
        status = "OK" if (quarantined == 0 and not parquet_errors) else "WARNING"
        err_msg = (
            f"Parquet upload failed for {len(parquet_errors)} paper(s): {parquet_errors[0]}"
            if parquet_errors
            else None
        )

        return StationResult(
            station_name=self.station_name,
            status=status,
            error=err_msg,
            details={"summary": summary},
        )
