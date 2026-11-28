"""Infrastructure adapter: Standalone daemon process serving SPECTER2 embeddings over UDP."""

from __future__ import annotations

import json
import logging
import socket
from typing import Any

from src.infrastructure.adapters.specter2_direct_transformer_adapter import (
    Specter2DirectTransformerAdapter,
)

logger = logging.getLogger(__name__)


class Specter2ModelInferenceDaemon:
    """UDP Server hosting the SPECTER2 model to eliminate Spark executor memory pressure."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 9555,
        model_name: str = "allenai/specter2_base",
        adapter_name: str = "allenai/specter2",
        device: str = "auto",
        buffer_size: int = 65535,
    ) -> None:
        self._host = host
        self._port = port
        self._buffer_size = buffer_size
        self._adapter = Specter2DirectTransformerAdapter(
            model_name=model_name,
            adapter_name=adapter_name,
            device=device,
        )
        self._running = False
        self._sock: socket.socket | None = None

    def start(self) -> None:
        """Eagerly load SPECTER2 weights, bind UDP socket, and serve requests."""
        warmup_info = self._adapter.warmup()
        logger.info("SPECTER2 UDP Daemon warmup status: %s", warmup_info)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind((self._host, self._port))
        self._running = True
        logger.info("SPECTER2 UDP Daemon listening on %s:%d", self._host, self._port)

        while self._running:
            try:
                data, addr = self._sock.recvfrom(self._buffer_size)
                if not data:
                    continue
                req: dict[str, Any] = json.loads(data.decode("utf-8"))
                texts: list[str] = req.get("texts", [])
                vectors = self._adapter.embed_texts(texts)
                resp = json.dumps({"vectors": vectors}, ensure_ascii=False).encode("utf-8")
                self._sock.sendto(resp, addr)
            except Exception as e:
                if self._running:
                    logger.error("Error processing UDP embedding request: %s", e)

    def stop(self) -> None:
        """Stop the daemon server."""
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None
