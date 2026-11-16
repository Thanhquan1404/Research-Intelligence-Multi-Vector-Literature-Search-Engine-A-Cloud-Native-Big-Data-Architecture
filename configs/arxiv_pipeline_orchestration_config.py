"""arXiv pipeline orchestration configuration controlling stations, thresholds, and limits."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ArxivPipelineOrchestrationConfig(BaseModel):
    """Configuration driving the arXiv acquisition, structuring, and audit pipeline."""

    # Discovery & Ingestion parameters
    categories: list[str] = Field(default_factory=lambda: ["cs.AI", "cs.LG", "cs.CL"])
    paper_limit: int = 30
    arxiv_api_url: str = "https://export.arxiv.org/api/query"
    arxiv_pdf_template: str = "https://arxiv.org/pdf/{id}.pdf"
    arxiv_sleep_seconds: float = 3.0
    timeout: int = 30
    pdf_timeout: int = 90
    user_agent: str = "AITrendPredictionViaArxivNews/1.0 (research; mailto:you@example.org)"

    # Metadata batch parameters
    metadata_batch_size: int = 15
    metadata_max_retries: int = 3
    metadata_backoff_base: int = 15
    metadata_inter_batch_sleep: float = 3.0

    # Processing & Quality Gate thresholds
    min_total_chars: int = 1000
    min_abstract_chars: int = 100
    max_unknown_sections: int = 5
    schema_prefix: str = "0.3.2"

    # Quality Audit parameters
    target_error_rate_pct: float = 10.0
    max_garbage_examples: int = 20
    include_stale_in_audit: bool = False

    # Pipeline Station switches (zero-param execution controls)
    skip_health_check: bool = False
    reprocess_only: bool = False
    force_download: bool = False
    run_audit: bool = True
    enable_telemetry_events: bool = True

    # Distributed Resilience & Size Gating
    max_raw_paper_size_bytes: int = 52_428_800  # 50 MB threshold
    allow_overwrite_existing: bool = False       # Ignore duplicates by default
    api_timeout_seconds: float = 30.0           # arXiv API request deadline
    download_timeout_seconds: float = 60.0      # PDF download deadline
    extraction_timeout_seconds: float = 45.0    # PyPDF extraction deadline
    max_retries: int = 3
    retry_backoff_base_seconds: float = 1.0
