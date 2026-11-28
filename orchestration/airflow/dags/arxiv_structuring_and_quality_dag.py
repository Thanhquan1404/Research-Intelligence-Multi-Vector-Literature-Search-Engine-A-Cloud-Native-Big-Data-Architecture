"""[ARCHIVED — Apache Airflow Deactivated]
Replaced by Standalone Managed Data Ingestion Worker:
  - Runner:   scripts/run_worker.py
  - Use Case: src/application/use_cases/run_managed_ingestion_worker_use_case.py (Stations 3-4)

Historical DAG: arXiv Paper Structuring, IMRaD Role Mapping & Quality Gate.
Orchestrated on Local Host (Node A / Apple Silicon M3) using local PySpark
and PyPDF text extraction, writing Snappy Parquet partitions to MinIO on Node B.
"""

from __future__ import annotations

import datetime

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

def _make_structuring_station(context: Context) -> PipelineStationProtocol:
    """Build Station 3: Paper Structuring Station."""
    container = PipelineDependencyInjectionContainer()
    return container.build_structuring_station()


def _make_audit_station(context: Context) -> PipelineStationProtocol:
    """Build Station 4: Document Quality Audit Station."""
    container = PipelineDependencyInjectionContainer()
    return container.build_audit_station()


default_args = {
    "owner": "arxiv_data_engineer",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": datetime.timedelta(minutes=1),
}

with DAG(
    dag_id="arxiv_structuring_quality_gate",
    default_args=default_args,
    description="Extracts raw PDF text, maps IMRaD roles, passes quality gate, and commits Parquet lake",
    schedule="30 * * * *",  # Offset by 30 mins from ingestion
    start_date=datetime.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["arxiv", "structuring", "pyspark", "node-a"],
    params={
        "batch_size": Param(25, type="integer", minimum=1, maximum=100),
    },
) as dag:

    task_structuring = PipelineStationOperator(
        task_id="pypdf_extract_and_text_normalize",
        station_factory=_make_structuring_station,
        doc_md="Extracts text streams via PyPDF, classifies IMRaD headings, and builds section trees.",
    )

    task_audit = PipelineStationOperator(
        task_id="document_quality_audit_v5",
        station_factory=_make_audit_station,
        doc_md="Evaluates section density gates, schema compliance, and commits Snappy Parquet partitions.",
    )

    task_structuring >> task_audit
