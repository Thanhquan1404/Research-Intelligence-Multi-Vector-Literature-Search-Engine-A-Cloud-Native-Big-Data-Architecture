"""Filesystem persistence adapter implementing ``DocumentRepositoryPort``."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from domain.models import IngestRecord, PaperMetadata, QualityGateResult
from shared.config import Settings
from shared.text_utils import slugify


class FilesystemDocumentRepository:
    """Persist arXiv discovery manifests, raw/extracted artifacts, and processed JSON."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def save_health_report(self, report: dict[str, Any]) -> Path:
        self._settings.health_dir.mkdir(parents=True, exist_ok=True)
        path = self._settings.health_dir / "health_check.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return path

    def save_discovered_papers(self, papers: list[PaperMetadata]) -> Path:
        self._settings.urls_dir.mkdir(parents=True, exist_ok=True)
        path = self._settings.urls_dir / "ai_post_urls.json"
        payload = [p.to_dict() for p in papers]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_discovered_papers(self) -> list[PaperMetadata]:
        path = self._settings.urls_dir / "ai_post_urls.json"
        if not path.exists():
            return []
        raw_items = json.loads(path.read_text(encoding="utf-8"))
        papers: list[PaperMetadata] = []
        for item in raw_items:
            if item.get("source", "arxiv") != "arxiv":
                continue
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
        self._settings.raw_dir.mkdir(parents=True, exist_ok=True)
        path = self._settings.raw_dir / "access_log.json"
        payload = [r.to_dict() for r in records]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_access_log(self) -> list[IngestRecord]:
        path = self._settings.raw_dir / "access_log.json"
        if not path.exists():
            return []
        raw_items = json.loads(path.read_text(encoding="utf-8"))
        records: list[IngestRecord] = []
        for item in raw_items:
            if item.get("source", "arxiv") != "arxiv":
                continue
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

    def save_extracted_text(
        self,
        arxiv_id: str,
        source_url: str,
        text: str,
    ) -> Path:
        self._settings.extracted_dir.mkdir(parents=True, exist_ok=True)
        path = self._settings.extracted_dir / f"arxiv_{slugify(arxiv_id)}.txt"
        path.write_text(text, encoding="utf-8")
        return path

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
            matches = sorted(self._settings.raw_dir.glob(pat))
            if matches:
                return matches[0]
        return None

    def load_v03_document(self, doc_id: str) -> dict[str, Any] | None:
        path = self._settings.arxiv_process_dir / doc_id / "v0.3.json"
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
        out_dir = self._settings.arxiv_process_dir / doc_id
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
        self._settings.arxiv_process_dir.mkdir(parents=True, exist_ok=True)
        self._settings.summary_json.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        with self._settings.summary_csv.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=[
                    "arxiv_id",
                    "doc_id",
                    "status",
                    "reasons",
                    "n_sections",
                    "total_chars",
                    "imrad_compliant",
                ],
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        "arxiv_id": row["arxiv_id"],
                        "doc_id": row["doc_id"],
                        "status": row["status"],
                        "reasons": "; ".join(row.get("reasons", [])),
                        "n_sections": row.get("n_sections", 0),
                        "total_chars": row.get("total_chars", 0),
                        "imrad_compliant": row.get("imrad_compliant", False),
                    }
                )
        return self._settings.summary_json, self._settings.summary_csv

    def list_processed_paper_dirs(self) -> list[Path]:
        if not self._settings.arxiv_process_dir.exists():
            return []
        return sorted(
            p for p in self._settings.arxiv_process_dir.iterdir() if p.is_dir()
        )

    def load_summary(self) -> dict[str, Any] | None:
        if not self._settings.summary_json.exists():
            return None
        try:
            return json.loads(self._settings.summary_json.read_text(encoding="utf-8"))
        except Exception:
            return None
