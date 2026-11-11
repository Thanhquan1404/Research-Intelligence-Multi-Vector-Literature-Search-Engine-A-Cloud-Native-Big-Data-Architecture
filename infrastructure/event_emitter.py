"""Thread-safe daily-rotating JSONL event emitter adapter."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from queue import Queue
from typing import Any


class JsonlEventEmitter:
    """Non-blocking background-thread writer emitting daily ``events_YYYY-MM-DD.jsonl``."""

    def __init__(self, log_dir: Path, run_id: str = "") -> None:
        log_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.path = log_dir / f"events_{today}.jsonl"
        self._queue: Queue[dict[str, Any] | None] = Queue()
        self._closed = False
        self._thread = threading.Thread(target=self._writer, daemon=True)
        self._thread.start()

    def emit(self, event_type: str, **data: Any) -> None:
        """Enqueue a structured telemetry event."""
        if self._closed:
            return
        self._queue.put(
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "run_id": self.run_id,
                "type": event_type,
                **data,
            }
        )

    def _writer(self) -> None:
        try:
            with self.path.open("a", encoding="utf-8") as fh:
                while True:
                    evt = self._queue.get()
                    if evt is None:
                        break
                    try:
                        fh.write(json.dumps(evt, ensure_ascii=False) + "\n")
                        fh.flush()
                    except Exception:
                        pass
        except Exception:
            pass

    def close(self) -> None:
        """Flush queued events and stop the writer thread."""
        if self._closed:
            return
        self._closed = True
        self._queue.put(None)
        self._thread.join(timeout=2)
