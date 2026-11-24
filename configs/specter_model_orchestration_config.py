"""Configuration dataclass for SPECTER2 embedding model orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SpecterModelOrchestrationConfig:
    """Typed settings for SPECTER2 model inference, TCP/UDP daemon communication, and internal security."""

    model_name: str = "allenai/specter2_base"
    adapter_name: str = "allenai/specter2"
    embedding_dimension: int = 768
    batch_size: int = 32
    device: str = "auto"
    adapter_mode: str = "in_process"  # "in_process", "tcp_daemon", "udp_daemon", or "mock"
    protocol: str = "tcp"             # "tcp" or "udp"
    host: str = "127.0.0.1"
    port: int = 9555
    api_key: str = ""
    timeout_seconds: float = 15.0
    buffer_size: int = 65535

    # Backwards compatibility accessors
    @property
    def udp_host(self) -> str:
        return self.host

    @property
    def udp_port(self) -> int:
        return self.port

    @property
    def udp_timeout_seconds(self) -> float:
        return self.timeout_seconds

    @property
    def udp_buffer_size(self) -> int:
        return self.buffer_size

    @classmethod
    def from_env(cls) -> SpecterModelOrchestrationConfig:
        """Create configuration reading optional environment variable overrides."""
        adapter_mode = (
            os.getenv("SPECTER_MODE")
            or os.getenv("SPECTER_ADAPTER_MODE")
            or "in_process"
        )
        protocol = os.getenv("SPECTER_PROTOCOL", "tcp" if "tcp" in adapter_mode else "udp")
        host = (
            os.getenv("SPECTER_HOST")
            or os.getenv("WINDOWS_HOST")
            or os.getenv("SPECTER_UDP_HOST")
            or "127.0.0.1"
        )
        port = int(os.getenv("SPECTER_PORT") or os.getenv("SPECTER_UDP_PORT") or "9555")
        api_key = os.getenv("SPECTER_API_KEY", "")
        timeout = float(
            os.getenv("SPECTER_SOCKET_TIMEOUT")
            or os.getenv("SPECTER_UDP_SOCKET_TIMEOUT")
            or "15.0"
        )
        buffer_size = int(os.getenv("SPECTER_UDP_BUFFER_SIZE", "65535"))

        return cls(
            model_name=os.getenv("SPECTER_MODEL_NAME", "allenai/specter2_base"),
            adapter_name=os.getenv("SPECTER_ADAPTER_NAME", "allenai/specter2"),
            embedding_dimension=int(os.getenv("SPECTER_EMBEDDING_DIM", "768")),
            batch_size=int(os.getenv("SPECTER_BATCH_SIZE", "32")),
            device=os.getenv("SPECTER_DEVICE", "auto"),
            adapter_mode=adapter_mode,
            protocol=protocol,
            host=host,
            port=port,
            api_key=api_key,
            timeout_seconds=timeout,
            buffer_size=buffer_size,
        )
