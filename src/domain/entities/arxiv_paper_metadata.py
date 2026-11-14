"""Authoritative arXiv paper metadata parsed from the Atom XML feed."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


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
