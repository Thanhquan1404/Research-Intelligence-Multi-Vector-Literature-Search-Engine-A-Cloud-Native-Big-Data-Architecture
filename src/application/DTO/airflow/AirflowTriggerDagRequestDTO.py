"""Request DTO for triggering an Airflow DAG run."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AirflowTriggerDagRequestDTO(BaseModel):
    """Payload to trigger an Airflow DAG run."""

    dag_id: str = Field("arxiv_raw_ingestion_pipeline", description="Target DAG ID")
    batch_size: int = Field(15, ge=1, le=100, description="Paper fetch limit (1 to 100)")
    categories: list[str] = Field(default_factory=lambda: ["cs.AI"], description="arXiv category filters")
    force_download: bool = Field(False, description="Whether to re-download existing files")
