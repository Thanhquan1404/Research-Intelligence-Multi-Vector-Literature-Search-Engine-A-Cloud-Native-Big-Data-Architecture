"""Infrastructure adapter: reads structured paper documents from local filesystem lake."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.domain.ports.paper_lake_reader_port import PaperLakeReaderPort


class FilesystemPaperLakeReaderAdapter(PaperLakeReaderPort):
    """Reads structured v0.3.json documents directly from data/arxiv_processing."""

    def __init__(self, processing_dir: Path | str = "data/arxiv_processing") -> None:
        self._processing_dir = Path(processing_dir)

    def read_paper_records(
        self,
        limit: int | None = None,
        skip_arxiv_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Scan processing directory for v0.3.json structured documents."""
        if not self._processing_dir.exists():
            return []

        records: list[dict[str, Any]] = []
        paper_dirs = sorted(self._processing_dir.iterdir())
        skip_set = skip_arxiv_ids or set()

        for p_dir in paper_dirs:
            if not p_dir.is_dir():
                continue
            v03_file = p_dir / "v0.3.json"
            if not v03_file.exists():
                continue

            try:
                content = json.loads(v03_file.read_text(encoding="utf-8"))
                aid = str(content.get("arxiv_id") or content.get("native_id") or "")
                if aid and aid in skip_set:
                    continue
                records.append(content)
                if limit and len(records) >= limit:
                    break
            except Exception:
                continue

        return records
