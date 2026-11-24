"""Configuration dataclass for PySpark engine and MinIO S3A connector."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PySparkLakeProcessingConfig:
    """Typed settings for PySpark master, executor memory, parallelism, and S3A connector."""

    master: str = "local[*]"
    app_name: str = "arxiv-specter2-vectorization-pipeline"
    driver_memory: str = "2g"
    executor_memory: str = "2g"
    offheap_enabled: bool = True
    offheap_size: str = "512m"
    parallelism: int = 4
    shuffle_partitions: int = 8
    speculation: bool = True

    # MinIO S3A connector
    s3a_endpoint: str = "http://localhost:9000"
    s3a_access_key: str = "minioadmin"
    s3a_secret_key: str = "minioadmin"
    s3a_path_style_access: bool = True
    s3a_fadvise: str = "random"
    s3a_readahead_range: str = "512K"

    @classmethod
    def from_env(cls) -> PySparkLakeProcessingConfig:
        """Create configuration reading optional environment variable overrides."""
        s3a_access_key = (
            os.getenv("SPARK_S3A_ACCESS_KEY")
            or os.getenv("MINIO_USER")
            or os.getenv("MINIO_ROOT_USER")
            or os.getenv("MINIO_ACCESS_KEY")
            or "minioadmin"
        )
        s3a_secret_key = (
            os.getenv("SPARK_S3A_SECRET_KEY")
            or os.getenv("MINIO_PASSWORD")
            or os.getenv("MINIO_ROOT_PASSWORD")
            or os.getenv("MINIO_SECRET_KEY")
            or "minioadmin"
        )
        return cls(
            master=os.getenv("SPARK_MASTER", "local[*]"),
            app_name=os.getenv("SPARK_APP_NAME", "arxiv-specter2-vectorization-pipeline"),
            driver_memory=os.getenv("SPARK_DRIVER_MEMORY", "2g"),
            executor_memory=os.getenv("SPARK_EXECUTOR_MEMORY", "2g"),
            offheap_enabled=os.getenv("SPARK_OFFHEAP_ENABLED", "true").lower() in ("true", "1", "yes"),
            offheap_size=os.getenv("SPARK_OFFHEAP_SIZE", "512m"),
            parallelism=int(os.getenv("SPARK_PARALLELISM", "4")),
            shuffle_partitions=int(os.getenv("SPARK_SHUFFLE_PARTITIONS", "8")),
            speculation=os.getenv("SPARK_SPECULATION", "true").lower() in ("true", "1", "yes"),
            s3a_endpoint=os.getenv("SPARK_S3A_ENDPOINT", "http://localhost:9000"),
            s3a_access_key=s3a_access_key,
            s3a_secret_key=s3a_secret_key,
            s3a_path_style_access=os.getenv("SPARK_S3A_PATH_STYLE_ACCESS", "true").lower() in ("true", "1", "yes"),
            s3a_fadvise=os.getenv("SPARK_S3A_FADVISE", "random"),
            s3a_readahead_range=os.getenv("SPARK_S3A_READAHEAD_RANGE", "512K"),
        )
