"""Thread-safe event emitter for the arXiv pipeline."""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from queue import Queue
from typing import Any

EVENTS_DIR = Path("data/events")


class Emitter:
    """Non-blocking event emitter. Writes JSONL, rotates daily."""

    def __init__(self, log_dir: Path = EVENTS_DIR, run_id: str = ""):
        log_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.path = log_dir / f"events_{today}.jsonl"
        self._queue: Queue = Queue()
        self._thread = threading.Thread(target=self._writer, daemon=True)
        self._thread.start()

    def emit(self, event_type: str, **data: Any) -> None:
        self._queue.put({
            "ts": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "type": event_type,
            **data,
        })

    def _writer(self) -> None:
        try:
            with self.path.open("a", encoding="utf-8") as f:
                while True:
                    evt = self._queue.get()
                    if evt is None:
                        break
                    try:
                        f.write(json.dumps(evt, ensure_ascii=False) + "\n")
                        f.flush()
                    except Exception:
                        pass
        except Exception:
            pass

    def close(self) -> None:
        self._queue.put(None)
        self._thread.join(timeout=2)