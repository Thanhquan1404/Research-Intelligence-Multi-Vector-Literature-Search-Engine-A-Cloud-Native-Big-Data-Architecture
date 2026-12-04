"""Configuration dataclass for bounded 5-10 MB Kaggle CSV ingestion."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class KaggleCsvIngestionConfig:
    """Typed settings for streaming kaggle/arXiv_scientific_dataset.csv."""

    csv_path: str = "kaggle/arXiv_scientific_dataset.csv"
    chunk_size_mb: int = 8
    batch_size: int = 50
    target_papers: int = 10_000
    categories: list[str] = field(default_factory=list)
    checkpoint_path: str = "data/worker/kaggle_csv_checkpoint.json"

    @classmethod
    def from_env(cls) -> KaggleCsvIngestionConfig:
        """Load Kaggle CSV ingestion settings with optional .env overrides."""
        raw_cats = os.getenv("KAGGLE_CSV_CATEGORIES", "").strip()
        cats = [c.strip() for c in raw_cats.split(",") if c.strip()] if raw_cats else []
        chunk_mb = max(5, min(10, int(os.getenv("KAGGLE_CSV_CHUNK_MB", "8"))))
        return cls(
            csv_path=os.getenv("KAGGLE_CSV_PATH", "kaggle/arXiv_scientific_dataset.csv"),
            chunk_size_mb=chunk_mb,
            batch_size=max(1, int(os.getenv("KAGGLE_CSV_BATCH_SIZE", "50"))),
            target_papers=max(1, int(os.getenv("KAGGLE_CSV_TARGET_PAPERS", "10000"))),
            categories=cats,
            checkpoint_path=os.getenv(
                "KAGGLE_CSV_CHECKPOINT_PATH",
                "data/worker/kaggle_csv_checkpoint.json",
            ),
        )
