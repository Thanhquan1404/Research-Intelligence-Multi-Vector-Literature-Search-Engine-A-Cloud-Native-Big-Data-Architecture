"""Domain port interface for loading princeton-nlp/LitSearch queries and corpus documents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Iterator


class LitSearchDatasetPort(ABC):
    """Port abstracting retrieval of LitSearch queries and corpus_clean documents."""

    @abstractmethod
    def load_queries(self) -> list[dict[str, Any]]:
        """Load all LitSearch evaluation queries with gold paper_id lists."""

    @abstractmethod
    def iter_corpus_clean(self) -> Iterator[dict[str, Any]]:
        """Stream corpus_clean documents yielding {paper_id, title, abstract, citations, full_paper}."""
