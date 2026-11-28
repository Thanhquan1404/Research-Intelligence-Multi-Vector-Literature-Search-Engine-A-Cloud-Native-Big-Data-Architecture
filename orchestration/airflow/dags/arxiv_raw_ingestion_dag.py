"""[ARCHIVED — Apache Airflow Deactivated]
Replaced by Standalone Managed Data Ingestion Worker:
  - Runner:   scripts/run_worker.py
  - Use Case: src/application/use_cases/run_managed_ingestion_worker_use_case.py
  - Config:   configs/ingestion_worker_orchestration_config.py (.env + data/worker/worker_settings.json)
  - API:      /api/v1/worker/*

Historical DAG: arXiv Raw Data Acquisition & Ingestion Pipeline.
Orchestrated on Local Host (Node A / Apple Silicon M3), storing preprints
into MinIO S3 Lake (Node B / 100.124.35.38:9000).
"""

from __future__ import annotations

import datetime
from typing import Any

from airflow import DAG
from airflow.models.param import Param
from airflow.utils.context import Context

from configs.pipeline_dependency_injection_container import (
    PipelineDependencyInjectionContainer,
)
from orchestration.airflow.operators.pipeline_station_operator import (
    PipelineStationOperator,
)
from src.application.stations.pipeline_station_protocol import (
    PipelineStationProtocol,
)
from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)

# -----------------------------------------------------------------------------
# Station Factory Functions (Instantiated via Composition Root)
# -----------------------------------------------------------------------------

def _make_health_station(context: Context) -> PipelineStationProtocol:
    """Build Station 1: API Connectivity Health Station."""
    container = PipelineDependencyInjectionContainer()
    return container.build_health_station()


def _make_discovery_station(context: Context) -> PipelineStationProtocol:
    """Build Station 2: Metadata Discovery Station (discover_only=True)."""
    params = context.get("params", {})
    batch_size = int(params.get("batch_size", 25))
    categories = list(params.get("categories", ["cs.AI", "cs.LG", "cs.CL"]))

    container = PipelineDependencyInjectionContainer()
    return ArxivPaperIngestionStation(
        api=container.get_arxiv_api_client(),
        downloader=container.get_pdf_downloader(),
        repo=container.get_document_repository(),
        categories=categories,
        limit=batch_size,
        discover_only=True,
        producer=container.get_streaming_producer(),
        blob_storage=container.get_transient_blob_storage(),
        dlq=container.get_dead_letter_queue(),
        arvix_urls_topic=container.kafka_config.arvix_urls_topic,
        pdf_ready_topic=container.kafka_config.pdf_ready_topic,
        raw_staging_bucket=container.minio_config.raw_staging_bucket,
        max_raw_paper_size_bytes=container.pipeline_config.max_raw_paper_size_bytes,
        allow_overwrite_existing=container.pipeline_config.allow_overwrite_existing,
    )


def _make_download_station(context: Context) -> PipelineStationProtocol:
    """Build Station 2: Polite PDF Binary Ingestion (download_only=True)."""
    params = context.get("params", {})
    batch_size = int(params.get("batch_size", 25))
    categories = list(params.get("categories", ["cs.AI", "cs.LG", "cs.CL"]))
    force_download = bool(params.get("force_download", False))

    container = PipelineDependencyInjectionContainer()
    return ArxivPaperIngestionStation(
        api=container.get_arxiv_api_client(),
        downloader=container.get_pdf_downloader(),
        repo=container.get_document_repository(),
        categories=categories,
        limit=batch_size,
        force_download=force_download,
        download_only=True,
        producer=container.get_streaming_producer(),
        blob_storage=container.get_transient_blob_storage(),
        dlq=container.get_dead_letter_queue(),
        arvix_urls_topic=container.kafka_config.arvix_urls_topic,
        pdf_ready_topic=container.kafka_config.pdf_ready_topic,
        raw_staging_bucket=container.minio_config.raw_staging_bucket,
        max_raw_paper_size_bytes=container.pipeline_config.max_raw_paper_size_bytes,
        allow_overwrite_existing=container.pipeline_config.allow_overwrite_existing,
    )


def _make_audit_station(context: Context) -> PipelineStationProtocol:
    """Build Station 4: Document Quality Audit Station."""
    container = PipelineDependencyInjectionContainer()
    return container.build_audit_station()


# -----------------------------------------------------------------------------
# DAG Definition
# -----------------------------------------------------------------------------

default_args = {
    "owner": "arxiv_data_engineer",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": datetime.timedelta(seconds=30),
    "retry_exponential_backoff": True,
    "max_retry_delay": datetime.timedelta(minutes=5),
}

with DAG(
    dag_id="arxiv_raw_ingestion_pipeline",
    default_args=default_args,
    description="Automated arXiv metadata discovery & polite PDF ingestion into MinIO S3 lake",
    schedule="0 * * * *",  # Hourly schedule
    start_date=datetime.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["arxiv", "ingestion", "minio", "node-a"],
    params={
        "batch_size": Param(25, type="integer", minimum=5, maximum=100, description="Preprints to fetch per cycle"),
        "categories": Param(["cs.AI", "cs.LG", "cs.CL"], type="array", description="arXiv category taxonomy"),
        "force_download": Param(False, type="boolean", description="Bypass existing lake cache"),
    },
) as dag:

    # Task 1: API Connectivity Health Check
    task_health_check = PipelineStationOperator(
        task_id="api_connectivity_health_check",
        station_factory=_make_health_station,
        doc_md="Probes export.arxiv.org Atom API gateway availability before harvesting.",
    )

    # Task 2: Metadata Discovery Feed Query
    task_discovery = PipelineStationOperator(
        task_id="atom_feed_metadata_discovery",
        station_factory=_make_discovery_station,
        doc_md="Queries arXiv Atom feeds, parses XML records, and checks MinIO for existing papers.",
    )

    # Task 3: Polite PDF Binary Download (Constrained to 1 pool slot)
    task_download = PipelineStationOperator(
        task_id="polite_pdf_binary_download",
        station_factory=_make_download_station,
        pool="arxiv_download_pool",  # Strict 1-slot pool enforcing polite 3-second throttle
        doc_md="Downloads PDF binaries politely with 3.0s delay and streams to MinIO raw-arxiv-pdfs.",
    )

    # Task 4: Quarantine Verification and Staging Commit
    task_commit_audit = PipelineStationOperator(
        task_id="quarantine_and_storage_commit",
        station_factory=_make_audit_station,
        doc_md="Validates SHA-1 checksums, registers preprints in lake, and routes corrupt files to DLQ.",
    )

    # Linear Pipeline Dependency Flow
    task_health_check >> task_discovery >> task_download >> task_commit_audit
