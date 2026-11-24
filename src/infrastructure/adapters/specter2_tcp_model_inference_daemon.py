"""Infrastructure adapter: Standalone daemon process serving SPECTER2 embeddings over TCP."""

from __future__ import annotations

import json
import logging
import socket
import threading
from typing import Any

from src.infrastructure.adapters.specter2_direct_transformer_adapter import (
    Specter2DirectTransformerAdapter,
)

logger = logging.getLogger(__name__)


class Specter2TcpModelInferenceDaemon:
    """TCP Server hosting the SPECTER2 model with internal API key security and memory isolation."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 9555,
        api_key: str = "",
        model_name: str = "allenai/specter2_base",
        adapter_name: str = "allenai/specter2",
        device: str = "auto",
        batch_size: int = 32,
        force_synthetic: bool = False,
    ) -> None:
        self._host = host
        self._port = port
        self._api_key = api_key
        self._adapter = Specter2DirectTransformerAdapter(
            model_name=model_name,
            adapter_name=adapter_name,
            device=device,
            batch_size=batch_size,
            force_synthetic_fallback=force_synthetic,
        )
        self._running = False
        self._sock: socket.socket | None = None

    def start(self, blocking: bool = True) -> None:
        """Bind TCP socket and start accepting client requests."""
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))
        self._sock.listen(128)
        self._running = True
        logger.info(
            "SPECTER2 TCP Daemon listening on %s:%d (Auth active: %s)",
            self._host,
            self._port,
            bool(self._api_key),
        )

        if blocking:
            self._serve_loop()
        else:
            thread = threading.Thread(target=self._serve_loop, daemon=True)
            thread.start()

    def _serve_loop(self) -> None:
        """Main connection acceptance loop."""
        while self._running:
            try:
                if not self._sock:
                    break
                client_sock, client_addr = self._sock.accept()
            except OSError:
                if not self._running:
                    break
                continue

            try:
                self._handle_client(client_sock, client_addr)
            except Exception as e:
                logger.error("Error handling client %s: %s", client_addr, e)

    def _handle_client(self, client_sock: socket.socket, client_addr: tuple[str, int]) -> None:
        """Read request until EOF, validate internal API key, run inference, and return response."""
        client_sock.settimeout(30.0)
        try:
            chunks: list[bytes] = []
            while True:
                data = client_sock.recv(4096)
                if not data:
                    break
                chunks.append(data)

            if not chunks:
                return

            req_bytes = b"".join(chunks)
            req: dict[str, Any] = json.loads(req_bytes.decode("utf-8"))

            # Security Gate: Validate internal API key if configured
            if self._api_key:
                client_key = req.get("api_key", "")
                if client_key != self._api_key:
                    logger.warning("Unauthorized inference attempt from %s (invalid api_key)", client_addr)
                    unauthorized_resp = json.dumps(
                        {
                            "status": "UNAUTHORIZED",
                            "error": "Invalid or missing SPECTER internal API key",
                        }
                    ).encode("utf-8")
                    client_sock.sendall(unauthorized_resp)
                    return

            cmd = req.get("command")
            if cmd in ("METRICS", "HEALTH"):
                metrics_data = self._collect_system_metrics()
                resp = json.dumps(
                    {
                        "status": "OK",
                        "metrics": metrics_data,
                    },
                    ensure_ascii=False,
                ).encode("utf-8")
                client_sock.sendall(resp)
                return

            texts: list[str] = req.get("texts", [])
            vectors = self._adapter.embed_texts(texts)
            resp = json.dumps(
                {
                    "status": "OK",
                    "vectors": vectors,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            client_sock.sendall(resp)

        except Exception as e:
            logger.error("Inference execution failure for client %s: %s", client_addr, e)
            try:
                err_resp = json.dumps({"status": "ERROR", "error": str(e)}).encode("utf-8")
                client_sock.sendall(err_resp)
            except Exception:
                pass
        finally:
            try:
                client_sock.close()
            except Exception:
                pass

    def _collect_system_metrics(self) -> dict[str, Any]:
        """Collect live host, CUDA GPU, CPU, and RAM telemetry."""
        import platform
        res: dict[str, Any] = {
            "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "cpu_pct": None,
            "memory_mb": None,
            "vram_mb": None,
            "vram_total_mb": None,
            "gpu_name": None,
            "cuda_available": False,
        }
        try:
            import psutil
            res["cpu_pct"] = round(psutil.cpu_percent(interval=None), 1)
            vm = psutil.virtual_memory()
            res["memory_mb"] = round(vm.used / (1024**2), 1)
            res["total_memory_mb"] = round(vm.total / (1024**2), 1)
        except Exception:
            pass

        try:
            import torch
            if torch.cuda.is_available():
                res["cuda_available"] = True
                res["gpu_name"] = torch.cuda.get_device_name(0)
                res["vram_mb"] = round(torch.cuda.memory_allocated(0) / (1024**2), 1)
                res["vram_reserved_mb"] = round(torch.cuda.memory_reserved(0) / (1024**2), 1)
                props = torch.cuda.get_device_properties(0)
                res["vram_total_mb"] = round(getattr(props, "total_memory", 0) / (1024**2), 1)
        except Exception:
            pass

        return res

    def stop(self) -> None:
        """Stop listening and terminate server."""
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None
        logger.info("SPECTER2 TCP Daemon stopped.")
