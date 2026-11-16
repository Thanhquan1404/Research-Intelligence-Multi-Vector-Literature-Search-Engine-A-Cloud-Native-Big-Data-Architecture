"""Configuration dataclass for SPECTER2 embedding model orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SpecterModelOrchestrationConfig:
    """Typed settings for SPECTER2 model inference and UDP daemon communication."""

    model_name: str = "allenai/specter2_base"
    adapter_name: str = "allenai/specter2"
    embedding_dimension: int = 768
    batch_size: int = 32
    device: str = "auto"
    adapter_mode: str = "in_process"  # "in_process", "udp_daemon", or "mock"
    udp_host: str = "127.0.0.1"
    udp_port: int = 9555
    udp_timeout_seconds: float = 5.0
    udp_buffer_size: int = 65535

    @classmethod
    def from_env(cls) -> SpecterModelOrchestrationConfig:
        """Create configuration reading optional environment variable overrides."""
        return cls(
            model_name=os.getenv("SPECTER_MODEL_NAME", "allenai/specter2_base"),
            adapter_name=os.getenv("SPECTER_ADAPTER_NAME", "allenai/specter2"),
            embedding_dimension=int(os.getenv("SPECTER_EMBEDDING_DIM", "768")),
            batch_size=int(os.getenv("SPECTER_BATCH_SIZE", "32")),
            device=os.getenv("SPECTER_DEVICE", "auto"),
            adapter_mode=os.getenv("SPECTER_ADAPTER_MODE", "in_process"),
            udp_host=os.getenv("SPECTER_UDP_HOST", "127.0.0.1"),
            udp_port=int(os.getenv("SPECTER_UDP_PORT", "9555")),
            udp_timeout_seconds=float(os.getenv("SPECTER_UDP_SOCKET_TIMEOUT", "5.0")),
            udp_buffer_size=int(os.getenv("SPECTER_UDP_BUFFER_SIZE", "65535")),
        )
