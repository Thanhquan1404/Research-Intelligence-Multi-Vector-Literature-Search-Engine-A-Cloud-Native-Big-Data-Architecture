"""Filesystem storage path configuration resolving data directories."""

from __future__ import annotations

from pathlib import Path
from pydantic import BaseModel, Field


def _resolve_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


class StoragePathConfig(BaseModel):
    """Resolves data, health, raw, processing, and event directories."""

    base_dir: Path = Field(default_factory=_resolve_project_root)
    data_dir: Path | None = None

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
        """Create required runtime data directories on disk."""
        for directory in (
            self.resolved_data_dir,
            self.health_dir,
            self.urls_dir,
            self.raw_dir,
            self.arxiv_process_dir,
            self.events_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)
