"""Filesystem persistence adapter implementing DocumentRepositoryPort."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Protocol

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.entities.paper_quality_gate_result import QualityGateResult
from src.shared.filesystem_safe_slugifier import slugify


class StoragePathProvider(Protocol):
    """Protocol defining the required filesystem storage directory paths."""

    @property
    def health_dir(self) -> Path: ...

    @property
    def urls_dir(self) -> Path: ...

    @property
    def raw_dir(self) -> Path: ...

    @property
    def arxiv_process_dir(self) -> Path: ...

    @property
    def summary_json(self) -> Path: ...

    @property
    def summary_csv(self) -> Path: ...


class FilesystemDocumentRepository:
    """Persist arXiv discovery manifests, raw PDFs, and processed JSON structures."""

    def __init__(self, paths: StoragePathProvider) -> None:
        self._paths = paths

    def save_health_report(self, report: list[dict[str, Any]] | dict[str, Any]) -> Path:
        self._paths.health_dir.mkdir(parents=True, exist_ok=True)
        path = self._paths.health_dir / "health_check.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return path

    def save_discovered_papers(self, papers: list[PaperMetadata]) -> Path:
        self._paths.urls_dir.mkdir(parents=True, exist_ok=True)
        path = self._paths.urls_dir / "ai_post_urls.json"
        payload = [p.to_dict() for p in papers]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_discovered_papers(self) -> list[PaperMetadata]:
        path = self._paths.urls_dir / "ai_post_urls.json"
        if not path.exists():
            return []
        raw_items = json.loads(path.read_text(encoding="utf-8"))
        papers: list[PaperMetadata] = []
        for item in raw_items:
            aid = item.get("arxiv_id") or item.get("source_native_id", "")
            if not aid:
                continue
            papers.append(
                PaperMetadata(
                    arxiv_id=aid,
                    title=item.get("title", ""),
                    abstract=item.get("abstract", ""),
                    authors=list(item.get("authors", [])),
                    primary_category=item.get("primary_category") or item.get("category", ""),
                    all_categories=list(item.get("all_categories", [])),
                    published=item.get("published", ""),
                    url=item.get("url", ""),
                    document_url=item.get("document_url", ""),
                )
            )
        return papers

    def save_access_log(self, records: list[IngestRecord]) -> Path:
        self._paths.raw_dir.mkdir(parents=True, exist_ok=True)
        path = self._paths.raw_dir / "access_log.json"
        payload = [r.to_dict() for r in records]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_access_log(self) -> list[IngestRecord]:
        path = self._paths.raw_dir / "access_log.json"
        if not path.exists():
            return []
        raw_items = json.loads(path.read_text(encoding="utf-8"))
        records: list[IngestRecord] = []
        for item in raw_items:
            aid = item.get("native_id") or item.get("arxiv_id", "")
            if not aid:
                continue
            records.append(
                IngestRecord(
                    native_id=aid,
                    document_url=item.get("document_url", ""),
                    status=item.get("status"),
                    error=item.get("error"),
                    raw_path=item.get("raw_path"),
                    bytes_size=int(item.get("bytes_size", 0) or 0),
                    source="arxiv",
                )
            )
        return records

    def find_raw_pdf(
        self,
        doc_id: str,
        raw_path_hint: str | None = None,
    ) -> Path | None:
        if raw_path_hint:
            hint = Path(raw_path_hint)
            if hint.exists():
                return hint
        slug = slugify(doc_id)
        for pat in (
            f"arxiv_{slug}_*.pdf",
            f"arxiv_{doc_id}_*.pdf",
            f"*{slug}*.pdf",
            f"*{doc_id}*.pdf",
        ):
            matches = sorted(self._paths.raw_dir.glob(pat))
            if matches:
                return matches[0]
        return None

    def load_v03_document(self, doc_id: str) -> dict[str, Any] | None:
        path = self._paths.arxiv_process_dir / doc_id / "v0.3.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def save_paper_output(
        self,
        doc_id: str,
        v03_doc: dict[str, Any] | None,
        gate_result: QualityGateResult,
    ) -> Path:
        out_dir = self._paths.arxiv_process_dir / doc_id
        out_dir.mkdir(parents=True, exist_ok=True)
        if v03_doc is not None:
            (out_dir / "v0.3.json").write_text(
                json.dumps(v03_doc, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        (out_dir / "quality_gate.json").write_text(
            json.dumps(gate_result.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return out_dir

    def save_batch_summary(
        self,
        summary: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> tuple[Path, Path]:
        self._paths.arxiv_process_dir.mkdir(parents=True, exist_ok=True)
        json_path = self._paths.summary_json
        json_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        csv_path = self._paths.summary_csv
        if rows:
            keys: list[str] = []
            seen_keys: set[str] = set()
            for row in rows:
                for k in row.keys():
                    if k not in seen_keys:
                        seen_keys.add(k)
                        keys.append(k)
            with csv_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(
                    fh, fieldnames=keys, extrasaction="ignore", restval=""
                )
                writer.writeheader()
                writer.writerows(rows)
        else:
            csv_path.write_text("", encoding="utf-8")

        return json_path, csv_path

    def list_processed_paper_dirs(self) -> list[Path]:
        if not self._paths.arxiv_process_dir.exists():
            return []
        return sorted(
            p
            for p in self._paths.arxiv_process_dir.iterdir()
            if p.is_dir() and not p.name.startswith((".", "_"))
        )

    def load_summary(self) -> dict[str, Any] | None:
        path = self._paths.summary_json
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
