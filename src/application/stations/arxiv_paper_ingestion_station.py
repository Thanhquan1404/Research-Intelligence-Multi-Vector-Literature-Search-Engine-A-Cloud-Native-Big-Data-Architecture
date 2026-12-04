"""Pipeline Station 2: Discovers arXiv paper metadata via Atom feeds, stages PDFs, and publishes events."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from src.application.stations.pipeline_station_protocol import StationResult
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.arxiv_pdf_downloader_port import PdfDownloaderPort
from src.domain.ports.dead_letter_queue_port import (
    DeadLetterQueuePort,
    NullDeadLetterQueue,
)
from src.domain.ports.parquet_data_lake_storage_port import (
    NullParquetDataLakeStorage,
    ParquetDataLakeStoragePort,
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
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)


class ArxivPaperIngestionStation:
    """Station discovering arXiv papers across categories, staging PDFs, and routing events."""

    def __init__(
        self,
        api: ArxivApiPort,
        downloader: PdfDownloaderPort,
        repo: DocumentRepositoryPort,
        categories: list[str] | None = None,
        limit: int = 30,
        force_download: bool = False,
        discover_only: bool = False,
        download_only: bool = False,
        on_progress: Callable[[int, int, IngestRecord], None] | None = None,
        producer: StreamingEventProducerPort | None = None,
        blob_storage: TransientBlobStoragePort | None = None,
        dlq: DeadLetterQueuePort | None = None,
        arvix_urls_topic: str = "arvix-urls",
        pdf_ready_topic: str = "pdf-ready",
        raw_staging_bucket: str = "raw-arxiv-pdfs",
        max_raw_paper_size_bytes: int = 52_428_800,
        allow_overwrite_existing: bool = False,
        parquet_lake: ParquetDataLakeStoragePort | None = None,
        parquet_lake_bucket: str = "arxiv-parquet-lake",
        rejected_registry: RejectedPaperRegistryPort | None = None,
        abstract_quality_gate: PaperTextQualityGateEvaluator | None = None,
        abstract_preprocessor: PaperNlpTextPreprocessor | None = None,
    ) -> None:
        self._api = api
        self._downloader = downloader
        self._repo = repo
        self._categories = categories or ["cs.AI", "cs.LG", "cs.CL"]
        self._limit = limit
        self._force_download = force_download
        self._discover_only = discover_only
        self._download_only = download_only
        self._on_progress = on_progress
        self._producer = producer or NullStreamingEventProducer()
        self._blob_storage = blob_storage or NullTransientBlobStorage()
        self._dlq = dlq or NullDeadLetterQueue()
        self._arvix_urls_topic = arvix_urls_topic
        self._pdf_ready_topic = pdf_ready_topic
        self._raw_staging_bucket = raw_staging_bucket
        self._max_raw_paper_size_bytes = max_raw_paper_size_bytes
        self._allow_overwrite_existing = allow_overwrite_existing
        self._parquet_lake = parquet_lake or NullParquetDataLakeStorage()
        self._parquet_lake_bucket = parquet_lake_bucket
        self._rejected_registry = rejected_registry or NullRejectedPaperRegistry()
        self._abstract_quality_gate = abstract_quality_gate
        self._abstract_preprocessor = abstract_preprocessor or PaperNlpTextPreprocessor()
        self._last_staging_errors: list[str] = []

    @property
    def station_name(self) -> str:
        return "ingest"

    def _is_already_ingested(self, paper: PaperMetadata) -> bool:
        """Return True if paper already exists in Parquet lake (unless overwrite/force is set)."""
        if self._force_download or self._allow_overwrite_existing:
            return False
        cat = paper.primary_category or "general"
        parquet_key = f"category={cat}/{paper.arxiv_id}.parquet"
        try:
            return self._parquet_lake.parquet_exists(self._parquet_lake_bucket, parquet_key)
        except Exception:
            return False

    def _fetch_category_page(self, category: str, page_size: int, start: int) -> list[PaperMetadata]:
        if start <= 0:
            return self._api.discover_by_category(category, page_size)
        try:
            return self._api.discover_by_category(category, page_size, start=start)
        except TypeError:
            return []

    def _passes_abstract_quality_gate(self, paper: PaperMetadata) -> bool:
        """Evaluate abstract text gate prior to downloading PDF binary."""
        if self._abstract_quality_gate is None:
            return True
        clean_abs = self._abstract_preprocessor.clean_text(paper.abstract or "")
        gate_res = self._abstract_quality_gate.evaluate(clean_abs)
        if not gate_res.passed:
            self._rejected_registry.mark_rejected(paper.arxiv_id, gate_res.reason)
            return False
        return True

    def discover(self, *, save: bool = True) -> list[PaperMetadata]:
        """Discover up to limit unique unseen embeddable arXiv papers across categories."""
        seen_ids: set[str] = set()
        rejected_ids: set[str] = (
            set()
            if (self._force_download or self._allow_overwrite_existing)
            else self._rejected_registry.load_rejected_ids()
        )
        discovered: list[PaperMetadata] = []
        max_pages_per_category = 50
        page_size = max(1, self._limit)

        for category in self._categories:
            if len(discovered) >= self._limit:
                break
            start = 0
            for _page in range(max_pages_per_category):
                if len(discovered) >= self._limit:
                    break
                batch = self._fetch_category_page(category, page_size, start)
                if not batch:
                    break
                for paper in batch:
                    if paper.arxiv_id in seen_ids:
                        continue
                    seen_ids.add(paper.arxiv_id)
                    if paper.arxiv_id in rejected_ids:
                        continue
                    if self._is_already_ingested(paper):
                        continue
                    if not self._passes_abstract_quality_gate(paper):
                        rejected_ids.add(paper.arxiv_id)
                        continue
                    discovered.append(paper)
                    # Publish discovered paper to Kafka arvix-urls topic
                    self._producer.publish(
                        topic=self._arvix_urls_topic,
                        key=paper.arxiv_id,
                        event_type="paper.discovered",
                        payload=paper.to_dict(),
                    )
                    if len(discovered) >= self._limit:
                        break
                if len(batch) < page_size:
                    break
                start += len(batch)
        self._producer.flush()
        if save:
            self._repo.save_discovered_papers(discovered)
        return discovered

    def download(
        self,
        papers: list[PaperMetadata],
        *,
        save_log: bool = True,
    ) -> list[IngestRecord]:
        """Download or reuse cached PDFs for papers and stage to MinIO."""
        records: list[IngestRecord] = []
        self._last_staging_errors = []
        total = len(papers)
        for index, paper in enumerate(papers, start=1):
            force = self._force_download or self._allow_overwrite_existing
            try:
                rec = self._downloader.download_pdf(
                    paper.arxiv_id,
                    paper.document_url,
                    force=force,
                )
            except Exception as exc:
                self._dlq.route_failure(
                    native_id=paper.arxiv_id,
                    stage="download",
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    failed_payload=paper.to_dict(),
                )
                rec = IngestRecord(
                    native_id=paper.arxiv_id,
                    document_url=paper.document_url,
                    status=None,
                    bytes_size=0,
                    error=f"{type(exc).__name__}: {exc}",
                )

            # Pre-check size limit: 50MB ceiling
            if rec.bytes_size > self._max_raw_paper_size_bytes:
                error_msg = (
                    f"Paper {paper.arxiv_id} size {rec.bytes_size} bytes exceeds "
                    f"limit of {self._max_raw_paper_size_bytes} bytes"
                )
                self._rejected_registry.mark_rejected(paper.arxiv_id, "PAPER_EXCEEDS_MAX_SIZE_50MB")
                self._dlq.route_failure(
                    native_id=paper.arxiv_id,
                    stage="download",
                    error_type="PaperExceedsMaxSizeError",
                    error_message=error_msg,
                    failed_payload=paper.to_dict(),
                    byte_size=rec.bytes_size,
                    raw_pdf_burned=True,
                )
                # Remove oversized local file if present
                if rec.raw_path:
                    Path(rec.raw_path).unlink(missing_ok=True)
                rec = IngestRecord(
                    native_id=paper.arxiv_id,
                    document_url=paper.document_url,
                    status=None,
                    bytes_size=rec.bytes_size,
                    error="PAPER_EXCEEDS_MAX_SIZE_50MB",
                )
            elif rec.error:
                self._rejected_registry.mark_rejected(paper.arxiv_id, rec.error)
                self._dlq.route_failure(
                    native_id=paper.arxiv_id,
                    stage="download",
                    error_type="DownloadError",
                    error_message=rec.error,
                    failed_payload=paper.to_dict(),
                )
            else:
                # Stage to MinIO raw-arxiv-pdfs and signal pdf-ready
                raw_s3_key = f"raw/{paper.arxiv_id}.pdf"
                local_file = Path(rec.raw_path) if rec.raw_path else None
                if local_file and local_file.exists():
                    try:
                        pdf_bytes = local_file.read_bytes()
                        self._blob_storage.put_blob(
                            bucket=self._raw_staging_bucket,
                            key=raw_s3_key,
                            data=pdf_bytes,
                        )
                        self._producer.publish(
                            topic=self._pdf_ready_topic,
                            key=paper.arxiv_id,
                            event_type="pdf.staged",
                            payload={
                                "arxiv_id": paper.arxiv_id,
                                "s3_bucket": self._raw_staging_bucket,
                                "s3_key": raw_s3_key,
                                "byte_size": rec.bytes_size,
                            },
                        )
                    except Exception as exc:
                        self._last_staging_errors.append(f"{paper.arxiv_id}: {type(exc).__name__}: {exc}")
                        self._dlq.route_failure(
                            native_id=paper.arxiv_id,
                            stage="staging",
                            error_type=type(exc).__name__,
                            error_message=str(exc),
                            failed_payload=paper.to_dict(),
                        )

            records.append(rec)
            if self._on_progress is not None:
                self._on_progress(index, total, rec)

        self._producer.flush()
        if save_log:
            self._repo.save_access_log(records)
        return records

    def execute(self) -> StationResult:
        """Execute discovery and/or PDF downloading."""
        if self._download_only:
            papers = self._repo.load_discovered_papers()[: self._limit]
        else:
            papers = self.discover(save=True)

        if self._discover_only:
            return StationResult(
                station_name=self.station_name,
                status="OK",
                details={
                    "discovered_count": len(papers),
                    "downloaded_count": 0,
                    "papers": papers,
                    "records": [],
                },
            )

        records = self.download(papers, save_log=True)
        failed_count = sum(1 for r in records if r.error is not None)
        staging_failed = len(self._last_staging_errors)
        status = (
            "OK"
            if (failed_count == 0 and staging_failed == 0)
            else ("FAIL" if records and failed_count >= len(records) else "WARNING")
        )
        err_msg = (
            f"MinIO staging failed for {staging_failed} paper(s): {self._last_staging_errors[0]}"
            if staging_failed > 0
            else None
        )

        return StationResult(
            station_name=self.station_name,
            status=status,
            error=err_msg,
            details={
                "discovered_count": len(papers),
                "downloaded_count": len(records),
                "failed_count": failed_count,
                "staging_failed_count": staging_failed,
                "papers": papers,
                "records": records,
            },
        )
