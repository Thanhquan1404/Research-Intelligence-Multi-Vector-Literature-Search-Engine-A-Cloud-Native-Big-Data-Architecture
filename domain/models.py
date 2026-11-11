"""Pure domain models for the arXiv raw-data pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Section:
    """Hierarchical section node extracted from an arXiv paper."""

    level: int
    heading: str
    content: str
    subsections: list["Section"] = field(default_factory=list)


@dataclass(frozen=True)
class PaperMetadata:
    """Authoritative arXiv paper metadata parsed from the Atom API."""

    arxiv_id: str
    title: str = ""
    abstract: str = ""
    authors: list[str] = field(default_factory=list)
    primary_category: str = ""
    all_categories: list[str] = field(default_factory=list)
    published: str = ""
    url: str = ""
    document_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": "arxiv",
            "category": self.primary_category,
            "source_native_id": self.arxiv_id,
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors,
            "primary_category": self.primary_category,
            "all_categories": self.all_categories,
            "url": self.url,
            "document_url": self.document_url,
            "published": self.published,
        }


@dataclass
class IngestRecord:
    """Outcome of downloading an arXiv PDF document."""

    native_id: str
    document_url: str
    status: int | None = None
    error: str | None = None
    raw_path: str | None = None
    bytes_size: int = 0
    source: str = "arxiv"

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "native_id": self.native_id,
            "document_url": self.document_url,
            "status": self.status,
            "error": self.error,
            "raw_path": self.raw_path,
            "bytes_size": self.bytes_size,
        }


@dataclass
class QualityGateResult:
    """Quality-gate evaluation result for a structured arXiv paper."""

    status: str
    validation_reasons: list[str]
    metrics: dict[str, Any]
    evaluated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "validation_reasons": self.validation_reasons,
            "metrics": self.metrics,
            "evaluated_at": self.evaluated_at,
        }
