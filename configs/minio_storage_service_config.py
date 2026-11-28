"""Configuration dataclass for MinIO S3 object storage."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MinioStorageServiceConfig:
    """Typed settings for MinIO S3 endpoints, credentials, and buckets."""

    enabled: bool = False
    endpoint_url: str = "localhost:9000"
    access_key: str = "minioadmin"
    secret_key: str = "minioadmin"
    secure: bool = False
    raw_staging_bucket: str = "raw-arxiv-pdfs"
    parquet_lake_bucket: str = "arxiv-parquet-lake"
    connect_timeout_seconds: float = 15.0
    burn_raw_after_structuring: bool = True

    @classmethod
    def from_env(cls) -> MinioStorageServiceConfig:
        """Create configuration reading optional environment variable overrides."""
        access_key = (
            os.getenv("MINIO_USER")
            or os.getenv("MINIO_ROOT_USER")
            or os.getenv("MINIO_ACCESS_KEY")
            or "minioadmin"
        )
        secret_key = (
            os.getenv("MINIO_PASSWORD")
            or os.getenv("MINIO_ROOT_PASSWORD")
            or os.getenv("MINIO_SECRET_KEY")
            or "minioadmin"
        )
        return cls(
            enabled=os.getenv("MINIO_ENABLED", "false").lower() in ("true", "1", "yes"),
            endpoint_url=os.getenv("MINIO_ENDPOINT", "localhost:9000"),
            access_key=access_key,
            secret_key=secret_key,
            secure=os.getenv("MINIO_SECURE", "false").lower() in ("true", "1", "yes"),
            raw_staging_bucket=os.getenv("MINIO_RAW_BUCKET", "raw-arxiv-pdfs"),
            parquet_lake_bucket=os.getenv("MINIO_LAKE_BUCKET", "arxiv-parquet-lake"),
            connect_timeout_seconds=float(os.getenv("MINIO_CONNECT_TIMEOUT", "15.0")),
            burn_raw_after_structuring=os.getenv(
                "MINIO_BURN_RAW_AFTER_STRUCTURING", "true"
            ).lower()
            in ("true", "1", "yes"),
        )
