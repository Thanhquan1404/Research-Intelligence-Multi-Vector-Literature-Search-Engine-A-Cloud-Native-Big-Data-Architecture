"""Typed configuration for Multi-Vector Search, Weighted RRF, and Cross-Encoder Reranking."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MultiVectorSearchConfig:
    """Typed runtime settings for multi-vector search and reranking."""

    # Weighted Reciprocal Rank Fusion Parameters
    rrf_k: int = 60
    weight_abstract: float = 0.6
    weight_methods: float = 0.4

    # Dynamic Candidate Quota Parameters
    quota_dense_normal: int = 150
    quota_sparse_normal: int = 50
    quota_dense_high_load: int = 15
    quota_sparse_high_load: int = 5
    concurrency_threshold_high_load: int = 10
    extreme_concurrency_threshold: int = 50

    # Minimum Cosine Similarity Threshold (> 0.50 strictly enforced)
    min_similarity_score: float = 0.50

    # Data Source: 'auto' (postgres if enabled else local_filesystem), 'postgres', 'local_filesystem'
    data_source: str = "auto"
    local_processing_dir: str = "data/arxiv_processing"

    # Cross-Encoder Reranking Model
    cross_encoder_model_name: str = "cross-encoder/ms-marco-MiniLM-L6-v2"
    cross_encoder_adapter_mode: str = "in_process"  # 'in_process' or 'mock'
    cross_encoder_device: str = "auto"  # 'auto', 'mps', 'cuda', 'cpu'
    cross_encoder_batch_size: int = 32
    cross_encoder_fallback_to_mock: bool = False

    # Search Defaults for CLI & API
    default_query: str = "transformer attention neural networks"
    default_top_k: int = 5

    @classmethod
    def from_env(cls) -> MultiVectorSearchConfig:
        """Construct configuration from environment variables with production defaults."""
        return cls(
            rrf_k=int(os.getenv("SEARCH_RRF_K", "60")),
            weight_abstract=float(os.getenv("SEARCH_WEIGHT_ABSTRACT", "0.6")),
            weight_methods=float(os.getenv("SEARCH_WEIGHT_METHODS", "0.4")),
            quota_dense_normal=int(os.getenv("SEARCH_QUOTA_DENSE_NORMAL", "150")),
            quota_sparse_normal=int(os.getenv("SEARCH_QUOTA_SPARSE_NORMAL", "50")),
            quota_dense_high_load=int(os.getenv("SEARCH_QUOTA_DENSE_HIGH_LOAD", "15")),
            quota_sparse_high_load=int(os.getenv("SEARCH_QUOTA_SPARSE_HIGH_LOAD", "5")),
            concurrency_threshold_high_load=int(
                os.getenv("SEARCH_CONCURRENCY_THRESHOLD_HIGH_LOAD", "10")
            ),
            extreme_concurrency_threshold=int(
                os.getenv("SEARCH_EXTREME_CONCURRENCY_THRESHOLD", "50")
            ),
            min_similarity_score=float(os.getenv("SEARCH_MIN_SIMILARITY_SCORE", "0.50")),
            data_source=os.getenv("SEARCH_DATA_SOURCE", "auto").lower(),
            local_processing_dir=os.getenv("STORAGE_PROCESSING_DIR", "data/arxiv_processing"),
            cross_encoder_model_name=os.getenv(
                "CROSS_ENCODER_MODEL_NAME", "cross-encoder/ms-marco-MiniLM-L6-v2"
            ),
            cross_encoder_adapter_mode=os.getenv(
                "CROSS_ENCODER_ADAPTER_MODE", "in_process"
            ).lower(),
            cross_encoder_device=os.getenv("CROSS_ENCODER_DEVICE", "auto").lower(),
            cross_encoder_batch_size=int(os.getenv("CROSS_ENCODER_BATCH_SIZE", "32")),
            cross_encoder_fallback_to_mock=os.getenv(
                "CROSS_ENCODER_FALLBACK_TO_MOCK", "false"
            ).lower()
            in ("true", "1", "yes"),
            default_query=os.getenv(
                "SEARCH_DEFAULT_QUERY", "transformer attention neural networks"
            ),
            default_top_k=int(os.getenv("SEARCH_DEFAULT_TOP_K", "5")),
        )
