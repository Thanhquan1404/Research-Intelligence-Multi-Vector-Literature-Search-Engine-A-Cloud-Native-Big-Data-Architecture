"""Configuration dataclass for PostgreSQL and pgvector database."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PgvectorStorageConfig:
    """Typed settings for PostgreSQL connection and pgvector indexes."""

    enabled: bool = False
    host: str = "localhost"
    port: int = 5432
    dbname: str = "arxiv_vectors"
    user: str = "arxiv_admin"
    password: str = "arxiv_password"
    pool_size: int = 6
    connect_timeout_seconds: float = 10.0
    hnsw_m: int = 16
    hnsw_ef_construction: int = 64
    hnsw_ef_search: int = 40

    @classmethod
    def from_env(cls) -> PgvectorStorageConfig:
        """Create configuration reading optional environment variable overrides."""
        return cls(
            enabled=os.getenv("PGVECTOR_ENABLED", "false").lower() in ("true", "1", "yes"),
            host=os.getenv("PGVECTOR_HOST", "localhost"),
            port=int(os.getenv("PGVECTOR_PORT", "5432")),
            dbname=os.getenv("PGVECTOR_DB", "arxiv_vectors"),
            user=os.getenv("PGVECTOR_USER", "arxiv_admin"),
            password=os.getenv("PGVECTOR_PASSWORD", "arxiv_password"),
            pool_size=int(os.getenv("PGVECTOR_POOL_SIZE", "6")),
            connect_timeout_seconds=float(os.getenv("PGVECTOR_CONNECT_TIMEOUT", "10.0")),
            hnsw_m=int(os.getenv("PGVECTOR_HNSW_M", "16")),
            hnsw_ef_construction=int(os.getenv("PGVECTOR_HNSW_EF_CONSTRUCTION", "64")),
            hnsw_ef_search=int(os.getenv("PGVECTOR_HNSW_EF_SEARCH", "40")),
        )
