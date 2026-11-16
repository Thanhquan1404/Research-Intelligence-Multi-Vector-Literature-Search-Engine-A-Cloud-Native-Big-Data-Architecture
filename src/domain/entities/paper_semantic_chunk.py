"""Domain entity representing a semantic passage chunk of a scientific paper."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PaperSemanticChunk:
    """Immutable value object representing an embedded semantic chunk."""

    chunk_id: str
    arxiv_id: str
    section_heading: str
    imrad_role: str
    chunk_index: int
    chunk_text: str
    token_count: int
    vector: list[float] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize semantic chunk to standard dictionary."""
        return {
            "chunk_id": self.chunk_id,
            "arxiv_id": self.arxiv_id,
            "section_heading": self.section_heading,
            "imrad_role": self.imrad_role,
            "chunk_index": self.chunk_index,
            "chunk_text": self.chunk_text,
            "token_count": self.token_count,
            "vector": list(self.vector),
        }
