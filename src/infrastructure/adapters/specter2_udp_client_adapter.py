"""Infrastructure adapter: UDP socket client communicating with SPECTER2 inference daemon."""

from __future__ import annotations

import json
import socket
from typing import Any

from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort


class Specter2UdpClientAdapter(SpecterModelEmbeddingPort):
    """Client sending text embedding requests over UDP to an isolated model daemon."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 9555,
        timeout: float = 5.0,
        max_retries: int = 2,
        buffer_size: int = 65535,
    ) -> None:
        self._host = host
        self._port = port
        self._timeout = timeout
        self._max_retries = max_retries
        self._buffer_size = buffer_size

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Send texts to UDP daemon and return 768-dim embedding vectors."""
        if not texts:
            return []

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(self._timeout)

        payload = json.dumps({"texts": texts}, ensure_ascii=False).encode("utf-8")
        last_error: Exception | None = None

        try:
            for attempt in range(self._max_retries + 1):
                try:
                    sock.sendto(payload, (self._host, self._port))
                    data, _ = sock.recvfrom(self._buffer_size)
                    response: dict[str, Any] = json.loads(data.decode("utf-8"))
                    vectors: list[list[float]] = response.get("vectors", [])
                    return vectors
                except socket.timeout as e:
                    last_error = e
                    continue
                except Exception as e:
                    last_error = e
                    break
        finally:
            sock.close()

        raise ConnectionError(
            f"Failed to obtain embeddings from SPECTER2 UDP daemon at {self._host}:{self._port}: {last_error}"
        )

    def get_embedding_dimension(self) -> int:
        return 768
