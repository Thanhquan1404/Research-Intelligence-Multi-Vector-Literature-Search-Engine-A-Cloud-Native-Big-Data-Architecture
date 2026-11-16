"""Hierarchical section node representation extracted from an arXiv PDF paper."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Section:
    """Hierarchical section node extracted from an arXiv paper."""

    level: int
    heading: str
    content: str
    subsections: list[Section] = field(default_factory=list)
