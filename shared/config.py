"""Typed configuration for the arXiv raw-data acquisition and processing pipeline."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic import BaseModel, Field


def _default_base_dir() -> Path:
    return Path(__file__).resolve().parent.parent


class Settings(BaseModel):
    """Centralized, typed settings for the arXiv-only pipeline."""

    base_dir: Path = Field(default_factory=_default_base_dir)
    data_dir: Path | None = None

    timeout: int = 30
    pdf_timeout: int = 90
    user_agent: str = "AISegmentationPipeline/1.0 (research; mailto:you@example.org)"

    per_source_limit: int = 30
    arxiv_categories: list[str] = Field(default_factory=lambda: ["cs.AI", "cs.LG", "cs.CL"])
    arxiv_api_url: str = "https://export.arxiv.org/api/query"
    arxiv_pdf_template: str = "https://arxiv.org/pdf/{id}.pdf"
    arxiv_sleep_seconds: float = 3.0

    metadata_batch_size: int = 15
    metadata_max_retries: int = 3
    metadata_backoff_base: int = 15
    metadata_inter_batch_sleep: float = 3.0

    arxiv_min_total_chars: int = 1000
    arxiv_min_abstract_chars: int = 100
    arxiv_min_core_ratio: float = 0.15
    arxiv_max_unknown_sections: int = 5
    current_schema_prefix: str = "0.3.2"

    @property
    def resolved_data_dir(self) -> Path:
        return self.data_dir if self.data_dir is not None else self.base_dir / "data"

    @property
    def health_dir(self) -> Path:
        return self.resolved_data_dir / "health"

    @property
    def urls_dir(self) -> Path:
        return self.resolved_data_dir / "post_urls"

    @property
    def raw_dir(self) -> Path:
        return self.resolved_data_dir / "raw_responses"

    @property
    def extracted_dir(self) -> Path:
        return self.resolved_data_dir / "extracted"

    @property
    def arxiv_process_dir(self) -> Path:
        return self.resolved_data_dir / "arxiv_processing"

    @property
    def events_dir(self) -> Path:
        return self.resolved_data_dir / "events"

    @property
    def summary_json(self) -> Path:
        return self.arxiv_process_dir / "_summary.json"

    @property
    def summary_csv(self) -> Path:
        return self.arxiv_process_dir / "_summary.csv"

    def ensure_dirs(self) -> None:
        """Create required runtime directories on disk."""
        for directory in (
            self.resolved_data_dir,
            self.health_dir,
            self.urls_dir,
            self.raw_dir,
            self.extracted_dir,
            self.arxiv_process_dir,
            self.events_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached default Settings instance."""
    return Settings()
