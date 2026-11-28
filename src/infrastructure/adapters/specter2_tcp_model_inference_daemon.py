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
        """Eagerly load SPECTER2 weights, bind TCP socket, and serve requests."""
        warmup_info = self._adapter.warmup()
        logger.info("SPECTER2 TCP Daemon warmup status: %s", warmup_info)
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
        """Collect live host, CUDA GPU, CPU, and RAM telemetry with stdlib fallbacks."""
        import os
        import platform
        import re
        import subprocess

        # Determine OS with accurate Windows 10/11 build differentiation
        os_name = f"{platform.system()} {platform.release()} ({platform.machine()})"
        if platform.system() == "Windows":
            try:
                ver_parts = platform.version().split(".")
                build = int(ver_parts[2]) if len(ver_parts) >= 3 else 0
                os_name = f"Windows 11 (Build {platform.version()})" if build >= 22000 else f"Windows 10 (Build {platform.version()})"
            except Exception:
                os_name = "Windows 11 Pro"
        elif platform.system() == "Darwin":
            try:
                mac_ver = platform.mac_ver()[0]
                os_name = f"macOS {mac_ver} ({platform.machine()})"
            except Exception:
                pass

        res: dict[str, Any] = {
            "os": os_name,
            "cpu_pct": None,
            "memory_mb": None,
            "total_memory_mb": None,
            "vram_mb": None,
            "vram_total_mb": None,
            "gpu_name": None,
            "cuda_available": False,
            "model_loaded": self._adapter.is_model_loaded,
            "synthetic_mode": self._adapter.is_synthetic_mode,
        }

        # 1. CPU & Memory via psutil (if available)
        try:
            import psutil
            res["cpu_pct"] = round(psutil.cpu_percent(interval=None), 1)
            vm = psutil.virtual_memory()
            res["memory_mb"] = round(vm.used / (1024**2), 1)
            res["total_memory_mb"] = round(vm.total / (1024**2), 1)
        except Exception:
            pass

        # 2. Stdlib Memory Fallback
        if res["memory_mb"] is None:
            if platform.system() == "Windows":
                try:
                    import ctypes
                    class MEMORYSTATUSEX(ctypes.Structure):
                        _fields_ = [
                            ("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                        ]
                    stat = MEMORYSTATUSEX()
                    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                        tot = round(stat.ullTotalPhys / (1024**2), 1)
                        avail = round(stat.ullAvailPhys / (1024**2), 1)
                        res["total_memory_mb"] = tot
                        res["memory_mb"] = round(tot - avail, 1)
                except Exception:
                    pass
            elif platform.system() == "Darwin":
                try:
                    ram_b = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=1).decode().strip())
                    res["total_memory_mb"] = round(ram_b / (1024**2), 1)
                    vm = subprocess.check_output(["vm_stat"], timeout=1).decode()
                    m_act = re.search(r"Pages active:\s+(\d+)", vm)
                    m_w = re.search(r"Pages wired down:\s+(\d+)", vm)
                    if m_act and m_w:
                        res["memory_mb"] = round(((int(m_act.group(1)) + int(m_w.group(1))) * 16384) / (1024**2), 1)
                except Exception:
                    pass

        # 3. Stdlib CPU Fallback
        if res["cpu_pct"] is None:
            if platform.system() == "Windows":
                try:
                    out = subprocess.check_output(["wmic", "cpu", "get", "loadpercentage"], timeout=2).decode()
                    nums = [int(s) for s in out.split() if s.isdigit()]
                    if nums:
                        res["cpu_pct"] = float(nums[0])
                except Exception:
                    pass
            else:
                try:
                    load1 = os.getloadavg()[0]
                    cores = os.cpu_count() or 1
                    res["cpu_pct"] = round((load1 / cores) * 100.0, 1)
                except Exception:
                    pass

        # 4. PyTorch CUDA GPU Telemetry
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

        # 5. nvidia-smi Fallback (if torch CUDA is unavailable or in CPU mode)
        if res["vram_mb"] is None:
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
                    timeout=2,
                ).decode().strip()
                if out:
                    first = out.split("\n")[0]
                    parts = [p.strip() for p in first.split(",")]
                    if len(parts) >= 3:
                        res["gpu_name"] = parts[0]
                        res["vram_mb"] = float(parts[1])
                        res["vram_total_mb"] = float(parts[2])
                        res["cuda_available"] = True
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
