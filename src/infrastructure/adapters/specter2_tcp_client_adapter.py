"""Infrastructure adapter: TCP socket client communicating with SPECTER2 inference daemon."""

from __future__ import annotations

import json
import logging
import socket
import time
from typing import Any

from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort

logger = logging.getLogger(__name__)


class Specter2TcpClientAdapter(SpecterModelEmbeddingPort):
    """Client sending text embedding requests over reliable TCP stream to a remote model daemon."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 9555,
        api_key: str = "",
        timeout: float = 15.0,
        max_retries: int = 2,
        retry_delay: float = 0.5,
    ) -> None:
        self._host = host
        self._port = port
        self._api_key = api_key
        self._timeout = timeout
        self._max_retries = max_retries
        self._retry_delay = retry_delay

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Send texts over TCP to the daemon and return 768-dimensional embedding vectors."""
        if not texts:
            return []

        payload_dict: dict[str, Any] = {
            "api_key": self._api_key,
            "texts": texts,
        }
        payload_bytes = json.dumps(payload_dict, ensure_ascii=False).encode("utf-8")
        last_error: Exception | None = None

        for attempt in range(self._max_retries + 1):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self._timeout)
            try:
                sock.connect((self._host, self._port))
                sock.sendall(payload_bytes)
                # Signal write EOF so server knows the full payload has arrived
                sock.shutdown(socket.SHUT_WR)

                # Receive full response in chunks
                chunks: list[bytes] = []
                while True:
                    data = sock.recv(4096)
                    if not data:
                        break
                    chunks.append(data)

                raw_response = b"".join(chunks).decode("utf-8")
                if not raw_response:
                    raise ConnectionResetError("Server closed connection without sending response.")

                resp_obj: dict[str, Any] = json.loads(raw_response)

                # Check security authorization status
                if resp_obj.get("status") == "UNAUTHORIZED":
                    err_msg = resp_obj.get("error", "Unauthorized access to SPECTER2 daemon.")
                    raise PermissionError(f"SPECTER2 TCP daemon rejected authentication: {err_msg}")

                if "error" in resp_obj and "vectors" not in resp_obj:
                    raise RuntimeError(f"SPECTER2 inference daemon error: {resp_obj['error']}")

                vectors: list[list[float]] = resp_obj.get("vectors", [])
                if len(vectors) != len(texts):
                    raise ValueError(
                        f"Mismatched vector count from daemon: expected {len(texts)}, got {len(vectors)}"
                    )

                return vectors

            except PermissionError:
                # Do not retry on authentication failure
                raise
            except Exception as e:
                last_error = e
                logger.warning(
                    "TCP inference request attempt %d failed for %s:%d: %s",
                    attempt + 1,
                    self._host,
                    self._port,
                    e,
                )
                if attempt < self._max_retries:
                    time.sleep(self._retry_delay)
            finally:
                sock.close()

        raise ConnectionError(
            f"Failed to obtain embeddings from SPECTER2 TCP daemon at {self._host}:{self._port}: {last_error}"
        )

    def get_embedding_dimension(self) -> int:
        """Return canonical vector dimension."""
        return 768
