"""Pipeline Station 5: Vectorizes structured papers into SPECTER2 embeddings."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable

from src.application.stations.pipeline_station_protocol import (
    PipelineStationProtocol,
    StationResult,
)
from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.ports.paper_lake_reader_port import PaperLakeReaderPort
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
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
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.ports.transient_blob_storage_port import (
    NullTransientBlobStorage,
    TransientBlobStoragePort,
)
from src.domain.services.paper_embedding_aggregator import PaperEmbeddingAggregator
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)
from src.domain.services.semantic_similarity_chunker import SemanticSimilarityChunker
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)

logger = logging.getLogger(__name__)


class ArxivPaperVectorizationStation(PipelineStationProtocol):
    """Orchestrates document reading, NLP cleaning, semantic chunking, and embedding."""

    def __init__(
        self,
        lake_reader: PaperLakeReaderPort,
        embedding_model: SpecterModelEmbeddingPort,
        vector_repo: PaperVectorRepositoryPort,
        preprocessor: PaperNlpTextPreprocessor | None = None,
        chunker: SemanticSimilarityChunker | None = None,
        aggregator: PaperEmbeddingAggregator | None = None,
        text_gate: PaperTextQualityGateEvaluator | None = None,
        vector_gate: VectorMathematicalIntegrityGate | None = None,
        emitter: EventEmitterPort | None = None,
        limit: int | None = None,
        on_progress: Callable[[int, int, str], None] | None = None,
        force_reembed: bool = False,
        blob_storage: TransientBlobStoragePort | None = None,
        parquet_lake: ParquetDataLakeStoragePort | None = None,
        rejected_registry: RejectedPaperRegistryPort | None = None,
        raw_staging_bucket: str = "raw-arxiv-pdfs",
        parquet_lake_bucket: str = "arxiv-parquet-lake",
    ) -> None:
        self._lake_reader = lake_reader
        self._embedding_model = embedding_model
        self._vector_repo = vector_repo
        self._preprocessor = preprocessor or PaperNlpTextPreprocessor()
        self._chunker = chunker or SemanticSimilarityChunker()
        dim = (
            embedding_model.get_embedding_dimension()
            if hasattr(embedding_model, "get_embedding_dimension")
            else 768
        )
        self._vector_gate = vector_gate or VectorMathematicalIntegrityGate(
            expected_dimension=dim
        )
        self._aggregator = aggregator or PaperEmbeddingAggregator(
            alpha=0.6, integrity_gate=self._vector_gate
        )
        self._text_gate = text_gate or PaperTextQualityGateEvaluator(
            min_tokens=50, min_density=0.80
        )
        self._emitter = emitter or NullEventEmitter()
        self._limit = limit
        self._on_progress = on_progress
        self._force_reembed = force_reembed
        self._blob_storage = blob_storage or NullTransientBlobStorage()
        self._parquet_lake = parquet_lake or NullParquetDataLakeStorage()
        self._rejected_registry = rejected_registry or NullRejectedPaperRegistry()
        self._raw_staging_bucket = raw_staging_bucket
        self._parquet_lake_bucket = parquet_lake_bucket

    @property
    def station_name(self) -> str:
        return "arxiv_paper_vectorization_station"

    def _extract_methods_text(self, document: dict[str, Any]) -> tuple[str, list[tuple[str, str]]]:
        """Extract all method sections and their headings from document body."""
        body = document.get("body", []) or []
        sections = document.get("sections", []) or []
        all_sections = body if body else sections

        method_texts: list[str] = []
        method_pairs: list[tuple[str, str]] = []

        def _walk(sec_list: Any) -> None:
            if not sec_list:
                return
            items = sec_list.values() if isinstance(sec_list, dict) else sec_list
            for sec in items:
                if not isinstance(sec, dict):
                    continue
                role_obj = sec.get("section_role")
                if isinstance(role_obj, dict):
                    role = str(role_obj.get("canonical_role", "") or "").lower()
                elif isinstance(role_obj, str):
                    role = role_obj.lower()
                else:
                    role = str(sec.get("imrad_role", "") or "").lower()

                heading = str(sec.get("heading", "") or "")
                text = str(sec.get("knowledge") or sec.get("text") or "")

                if "method" in role or "method" in heading.lower():
                    if text.strip():
                        method_texts.append(text)
                        method_pairs.append((heading, text))

                children = sec.get("subsections") or sec.get("children")
                if children:
                    _walk(children)

        _walk(all_sections)
        combined_text = "\n\n".join(method_texts)
        return combined_text, method_pairs

    def _embed_texts_batched(
        self,
        texts: list[str],
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Embed texts in bounded batches to maximize GPU throughput and avoid socket timeouts."""
        if not texts:
            return []
        if len(texts) <= batch_size:
            return self._embedding_model.embed_texts(texts)
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            vectors.extend(self._embedding_model.embed_texts(texts[i : i + batch_size]))
        return vectors

    def process_single_paper(
        self,
        document: dict[str, Any],
        *,
        precomputed_abstract_vector: list[float] | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        """Process a single structured document into vectors, recording stage durations."""
        start_total = time.perf_counter()
        timings: dict[str, float] = {}

        # 1. Extract metadata
        front_matter = document.get("front_matter", {}) or {}
        raw_doc_id = str(document.get("doc_id") or "")
        parsed_id = raw_doc_id.replace("arxiv_", "") if raw_doc_id.startswith("arxiv_") else raw_doc_id

        arxiv_id = str(
            document.get("native_id")
            or document.get("arxiv_id")
            or front_matter.get("arxiv_id")
            or parsed_id
        )

        title = str(document.get("title") or front_matter.get("title"))
        primary_category = str(
            document.get("primary_category")
            or front_matter.get("primary_category")
        )

        abstract_raw = front_matter.get("abstract") or document.get("abstract")
        if isinstance(abstract_raw, dict):
            abstract_text = str(abstract_raw.get("knowledge"))
        else:
            abstract_text = str(abstract_raw)

        # 2. NLP Preprocessing
        t0 = time.perf_counter()
        clean_abstract = self._preprocessor.clean_text(abstract_text)
        methods_raw, method_pairs = self._extract_methods_text(document)
        clean_methods = self._preprocessor.clean_text(methods_raw)
        timings["nlp_preprocessing_ms"] = (time.perf_counter() - t0) * 1000.0

        # Stage 1: Pre-Transmission Semantic Quality Gate
        # Validate Abstract Text Floor & Density
        abs_gate = self._text_gate.evaluate(clean_abstract)
        if not abs_gate.passed:
            logger.warning(
                "Paper arXiv:%s abstract failed text quality gate: %s",
                arxiv_id,
                abs_gate.reason,
            )
            self._emitter.emit(
                "paper.vector_skipped",
                arxiv_id=arxiv_id,
                reason=abs_gate.reason,
            )
            return {
                "arxiv_id": arxiv_id,
                "status": "skipped",
                "reason": abs_gate.reason,
                "chunk_count": 0,
                "timings": {"total_duration_ms": (time.perf_counter() - start_total) * 1000.0},
            }

        # Validate Methods Text Floor & Density (Option A: Graceful Fallback)
        method_gate = self._text_gate.evaluate(clean_methods)
        has_valid_methods = method_gate.passed
        if not has_valid_methods:
            logger.info(
                "Paper arXiv:%s method section failed text gate (%s). Using abstract-only fallback.",
                arxiv_id,
                method_gate.reason,
            )

        # 3. Model Embedding (Abstract — reuse cross-paper batched vector when provided)
        t1 = time.perf_counter()
        if precomputed_abstract_vector is not None:
            abstract_vector = precomputed_abstract_vector
        else:
            abstract_prompt = f"{title} [SEP] {clean_abstract}" if title else clean_abstract
            abstract_vectors = self._embed_texts_batched([abstract_prompt])
            abstract_vector = abstract_vectors[0] if abstract_vectors else [0.0] * 768
        timings["abstract_embedding_ms"] = (time.perf_counter() - t1) * 1000.0

        # 4. Semantic Chunking (Methods - Only executed if Method Gate Passed)
        t2 = time.perf_counter()
        chunks: list[PaperSemanticChunk] = []
        if has_valid_methods:
            if method_pairs:
                for heading, raw_sec_text in method_pairs:
                    clean_sec_text = self._preprocessor.clean_text(raw_sec_text)
                    sec_gate = self._text_gate.evaluate(clean_sec_text)
                    if not sec_gate.passed:
                        continue
                    sec_chunks = self._chunker.chunk_section(
                        arxiv_id=arxiv_id,
                        section_heading=heading,
                        imrad_role="methods",
                        text=clean_sec_text,
                        embed_fn=self._embed_texts_batched,
                    )
                    chunks.extend(sec_chunks)
            elif clean_methods:
                chunks = self._chunker.chunk_section(
                    arxiv_id=arxiv_id,
                    section_heading="Methodology",
                    imrad_role="methods",
                    text=clean_methods,
                    embed_fn=self._embed_texts_batched,
                )
        timings["semantic_chunking_ms"] = (time.perf_counter() - t2) * 1000.0

        # 5. Aggregation
        t3 = time.perf_counter()
        record = self._aggregator.aggregate(
            arxiv_id=arxiv_id,
            title=title,
            primary_category=primary_category,
            abstract_vector=abstract_vector,
            chunks=chunks,
            abstract_text=clean_abstract,
        )
        timings["vector_aggregation_ms"] = (time.perf_counter() - t3) * 1000.0

        # 6. Repository Persistence / Console Output
        t4 = time.perf_counter()
        if persist:
            self._vector_repo.save_paper_vector(record)
        timings["persistence_ms"] = (time.perf_counter() - t4) * 1000.0

        timings["total_duration_ms"] = (time.perf_counter() - start_total) * 1000.0

        self._emitter.emit(
            "paper.vectorized",
            arxiv_id=arxiv_id,
            chunks_count=len(chunks),
            total_duration_ms=timings["total_duration_ms"],
        )

        out: dict[str, Any] = {
            "arxiv_id": arxiv_id,
            "status": "success",
            "chunk_count": len(chunks),
            "timings": timings,
        }
        if not persist:
            out["_record"] = record
        return out

    def _extract_doc_arxiv_id(self, doc: dict[str, Any]) -> str:
        front_matter = doc.get("front_matter", {}) or {}
        raw_doc_id = str(doc.get("doc_id") or "")
        parsed_id = raw_doc_id.replace("arxiv_", "") if raw_doc_id.startswith("arxiv_") else raw_doc_id
        return str(
            doc.get("native_id")
            or doc.get("arxiv_id")
            or front_matter.get("arxiv_id")
            or parsed_id
        )

    def _rollback_unembeddable_paper(
        self,
        arxiv_id: str,
        primary_category: str,
        lake_object_key: str | None,
        reason: str,
        *,
        mark_rejected: bool = True,
    ) -> None:
        """Delete raw PDF and Parquet artifacts when a paper cannot be embedded into PgVector."""
        raw_key = f"raw/{arxiv_id}.pdf"
        parquet_key = lake_object_key or f"category={primary_category or 'general'}/{arxiv_id}.parquet"
        burned = self._blob_storage.burn_blob(self._raw_staging_bucket, raw_key)
        deleted_pq = self._parquet_lake.delete_parquet(self._parquet_lake_bucket, parquet_key)
        if mark_rejected:
            self._rejected_registry.mark_rejected(arxiv_id, reason)
        logger.info(
            "Rolled back unembeddable paper arXiv:%s (raw_burned=%s, parquet_deleted=%s, reason=%s)",
            arxiv_id,
            burned,
            deleted_pq,
            reason,
        )

    def execute(self) -> StationResult:
        """Run vectorization station over unembedded papers (or all when force_reembed=True)."""
        start_station = time.perf_counter()
        skip_ids: set[str] = set()
        if not self._force_reembed and hasattr(self._vector_repo, "list_existing_arxiv_ids"):
            try:
                skip_ids = set(self._vector_repo.list_existing_arxiv_ids())
            except Exception as exc:
                logger.warning("Could not fetch existing vector IDs (%s); continuing.", exc)

        try:
            documents = self._lake_reader.read_paper_records(
                limit=self._limit,
                skip_arxiv_ids=skip_ids if not self._force_reembed else None,
            )
        except TypeError:
            documents = self._lake_reader.read_paper_records(limit=self._limit)

        if not documents:
            return StationResult(
                station_name=self.station_name,
                status="SKIPPED",
                details={"reason": "No pending paper documents found in lake reader source."},
            )

        vectorized_count = 0
        skipped_count = 0
        rolled_back_count = 0
        total_chunks = 0
        paper_timings: list[dict[str, Any]] = []

        # Pre-batch abstract embeddings across all pending documents (up to 32 per RPC)
        pending_docs: list[tuple[int, dict[str, Any], str, str, str | None]] = []
        abstract_prompts: list[str] = []
        prompt_indices: list[int] = []
        for idx, doc in enumerate(documents, start=1):
            aid = self._extract_doc_arxiv_id(doc) or f"doc_{idx}"
            front_matter = doc.get("front_matter", {}) or {}
            primary_cat = str(
                doc.get("primary_category") or front_matter.get("primary_category") or "general"
            )
            lake_key = doc.get("_lake_object_key")
            if not self._force_reembed and self._vector_repo.paper_vector_exists(aid):
                skipped_count += 1
                continue
            title = str(doc.get("title") or front_matter.get("title") or "")
            abs_raw = front_matter.get("abstract") or doc.get("abstract")
            abs_text = str(abs_raw.get("knowledge")) if isinstance(abs_raw, dict) else str(abs_raw or "")
            clean_abs = self._preprocessor.clean_text(abs_text)
            if self._text_gate.evaluate(clean_abs).passed:
                prompt_indices.append(len(pending_docs))
                abstract_prompts.append(f"{title} [SEP] {clean_abs}" if title else clean_abs)
            pending_docs.append((idx, doc, aid, primary_cat, lake_key))

        precomputed_abstracts: dict[int, list[float]] = {}
        if abstract_prompts:
            try:
                batch_vecs = self._embed_texts_batched(abstract_prompts, batch_size=32)
                for p_idx, vec in zip(prompt_indices, batch_vecs):
                    precomputed_abstracts[p_idx] = vec
            except Exception as batch_exc:
                logger.warning(
                    "Batched abstract embedding failed (%s); falling back to per-paper embedding.",
                    batch_exc,
                )

        use_batch_save = (
            hasattr(self._vector_repo, "save_paper_vectors_batch")
            and len(pending_docs) > 1
        )
        pending_records: list[Any] = []

        for p_idx, (idx, doc, aid, primary_cat, lake_key) in enumerate(pending_docs):
            if self._on_progress:
                self._on_progress(idx, len(documents), aid)

            try:
                res = self.process_single_paper(
                    doc,
                    precomputed_abstract_vector=precomputed_abstracts.get(p_idx),
                    persist=not use_batch_save,
                )
                if res.get("status") == "success":
                    if use_batch_save and "_record" in res:
                        pending_records.append(res.pop("_record"))
                    vectorized_count += 1
                else:
                    skipped_count += 1
                    rolled_back_count += 1
                    self._rollback_unembeddable_paper(
                        aid,
                        primary_cat,
                        lake_key,
                        str(res.get("reason") or "QUALITY_GATE_SKIPPED"),
                        mark_rejected=True,
                    )
                total_chunks += res.get("chunk_count", 0)
                paper_timings.append(res)
            except Exception as e:
                logger.error("Failed to vectorize document %s: %s", aid, e)
                skipped_count += 1
                rolled_back_count += 1
                self._rollback_unembeddable_paper(
                    aid,
                    primary_cat,
                    lake_key,
                    f"{type(e).__name__}: {e}",
                    mark_rejected=isinstance(e, ValueError),
                )

        if use_batch_save and pending_records:
            try:
                self._vector_repo.save_paper_vectors_batch(pending_records)
            except Exception as batch_db_exc:
                logger.warning(
                    "Bulk batch save failed (%s); falling back to per-record save.",
                    batch_db_exc,
                )
                for rec in pending_records:
                    self._vector_repo.save_paper_vector(rec)

        total_station_duration_s = time.perf_counter() - start_station
        avg_paper_ms = (
            (total_station_duration_s * 1000.0 / vectorized_count)
            if vectorized_count > 0
            else 0.0
        )

        return StationResult(
            station_name=self.station_name,
            status="OK" if vectorized_count > 0 else ("WARNING" if skipped_count > 0 else "SKIPPED"),
            details={
                "papers_vectorized": vectorized_count,
                "papers_skipped": skipped_count,
                "papers_rolled_back": rolled_back_count,
                "total_chunks_created": total_chunks,
                "total_duration_seconds": round(total_station_duration_s, 3),
                "avg_paper_latency_ms": round(avg_paper_ms, 2),
                "per_paper_metrics": paper_timings,
            },
        )
