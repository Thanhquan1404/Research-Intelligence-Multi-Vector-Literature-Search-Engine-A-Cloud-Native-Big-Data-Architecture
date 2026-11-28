"""Infrastructure repository: atomic JSON persistence for rejected unembeddable arXiv IDs."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.ports.rejected_paper_registry_port import RejectedPaperRegistryPort


class JsonRejectedPaperRegistry(RejectedPaperRegistryPort):
    """Thread-safe atomic JSON registry preventing repeated re-ingestion of unembeddable papers."""

    def __init__(self, registry_path: str | Path = "data/worker/rejected_arxiv_ids.json") -> None:
        self._path = Path(registry_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _read_map(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _atomic_write_map(self, data: dict[str, Any]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(f".json.tmp.{os.getpid()}.{threading.get_ident()}")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self._path)

    def load_rejected_ids(self) -> set[str]:
        with self._lock:
            return set(self._read_map().keys())

    def mark_rejected(self, arxiv_id: str, reason: str = "") -> None:
        if not arxiv_id:
            return
        with self._lock:
            data = self._read_map()
            data[arxiv_id] = {
                "reason": reason,
                "rejected_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            self._atomic_write_map(data)

    def is_rejected(self, arxiv_id: str) -> bool:
        with self._lock:
            return arxiv_id in self._read_map()
