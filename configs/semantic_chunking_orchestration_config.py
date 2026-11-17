"""Configuration dataclass for semantic chunking and NLP preprocessing."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SemanticChunkingOrchestrationConfig:
    """Typed settings for sentence similarity chunking, breakpoints, and safeguards."""

    strategy: str = "percentile"  # "percentile", "fixed", or "max_min"
    percentile: float = 0.90
    fixed_threshold: float = 0.65
    min_tokens: int = 50
    max_tokens: int = 512
    window_size: int = 1
    fusion_alpha: float = 0.6
    min_section_tokens: int = 50
    min_information_density: float = 0.80

    @classmethod
    def from_env(cls) -> SemanticChunkingOrchestrationConfig:
        """Create configuration reading optional environment variable overrides."""
        return cls(
            strategy=os.getenv("CHUNKING_STRATEGY", "percentile"),
            percentile=float(os.getenv("CHUNKING_PERCENTILE", "0.90")),
            fixed_threshold=float(os.getenv("CHUNKING_FIXED_THRESHOLD", "0.65")),
            min_tokens=int(os.getenv("CHUNKING_MIN_TOKENS", "50")),
            max_tokens=int(os.getenv("CHUNKING_MAX_TOKENS", "512")),
            window_size=int(os.getenv("CHUNKING_WINDOW_SIZE", "1")),
            fusion_alpha=float(os.getenv("CHUNKING_FUSION_ALPHA", "0.6")),
            min_section_tokens=int(os.getenv("CHUNKING_MIN_SECTION_TOKENS", "50")),
            min_information_density=float(os.getenv("CHUNKING_MIN_INFO_DENSITY", "0.80")),
        )
