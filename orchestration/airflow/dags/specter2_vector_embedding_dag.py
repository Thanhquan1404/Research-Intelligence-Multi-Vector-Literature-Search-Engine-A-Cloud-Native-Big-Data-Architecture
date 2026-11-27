"""[ARCHIVED — Apache Airflow Deactivated]
Replaced by Standalone Managed Data Ingestion Worker (Station 5 chaining):
  - Runner:   scripts/run_worker.py
  - Use Case: src/application/use_cases/run_managed_ingestion_worker_use_case.py
  - Pre-Flight Gate: src/infrastructure/adapters/pipeline_stage_readiness_prober_adapter.py

Historical DAG: Remote Neural Embedding & PostgreSQL pgvector Upsert.
Orchestrated on Local Host (Node A), dispatching batch inference requests
to Node C GPU daemon (100.110.42.27:9555) and committing 768-dim embeddings
to PostgreSQL 16 on Node B (100.124.35.38:5432).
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

def _make_vectorization_station(context: Context) -> PipelineStationProtocol:
    """Build Station 5: Paper Vectorization Station."""
    container = PipelineDependencyInjectionContainer()
    return container.build_vectorization_station()


default_args = {
    "owner": "arxiv_mlops_engineer",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": datetime.timedelta(seconds=45),
}

with DAG(
    dag_id="specter2_vector_embedding_job",
    default_args=default_args,
    description="Slides token windows, queries remote Node C GPU SPECTER2 daemon, and upserts pgvector",
    schedule="45 * * * *",
    start_date=datetime.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["arxiv", "embedding", "specter2", "pgvector", "node-a"],
    params={
        "batch_size": Param(25, type="integer", minimum=1, maximum=100),
    },
) as dag:

    task_vectorize = PipelineStationOperator(
        task_id="specter2_inference_and_pgvector_upsert",
        station_factory=_make_vectorization_station,
        doc_md="Dispatches gRPC/TCP batches to Node C GPU SPECTER2 daemon and upserts vectors to Node B.",
    )
