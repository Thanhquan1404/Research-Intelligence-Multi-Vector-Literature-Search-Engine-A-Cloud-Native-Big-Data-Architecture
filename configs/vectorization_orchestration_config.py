"""Configuration dataclass for vectorization pipeline station orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorizationOrchestrationConfig:
    """Typed settings for vectorization execution, local benchmarking, and output targets."""

    use_local_lake: bool = True
    output_mode: str = "console"  # "console" or "postgres"
    benchmark_stage_timings: bool = True
    limit_papers: int = 10
    local_processing_dir: str = "data/arxiv_processing"

    @classmethod
    def from_env(cls) -> VectorizationOrchestrationConfig:
        """Create configuration reading optional environment variable overrides."""
        return cls(
            use_local_lake=os.getenv("VECTORIZATION_LOCAL_BENCHMARK", "true").lower() in ("true", "1", "yes"),
            output_mode=os.getenv("VECTORIZATION_OUTPUT_MODE", "console"),
            benchmark_stage_timings=os.getenv("VECTORIZATION_BENCHMARK_TIMINGS", "true").lower() in ("true", "1", "yes"),
            limit_papers=int(os.getenv("VECTORIZATION_PAPER_LIMIT", "10")),
            local_processing_dir=os.getenv("STORAGE_PROCESSING_DIR", "data/arxiv_processing"),
        )
