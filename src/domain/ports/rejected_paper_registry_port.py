"""Domain port interface for tracking permanently rejected unembeddable arXiv paper IDs."""

from __future__ import annotations

from abc import ABC, abstractmethod


class RejectedPaperRegistryPort(ABC):
    """Port persisting arXiv IDs that failed quality/structuring gates so cycles skip them."""

    @abstractmethod
    def load_rejected_ids(self) -> set[str]:
        """Return set of all rejected arXiv IDs."""

    @abstractmethod
    def mark_rejected(self, arxiv_id: str, reason: str = "") -> None:
        """Record an arXiv ID as rejected with an optional reason."""

    @abstractmethod
    def is_rejected(self, arxiv_id: str) -> bool:
        """Return True if the arXiv ID has been permanently rejected."""


class NullRejectedPaperRegistry(RejectedPaperRegistryPort):
    """In-memory / no-op registry used when persistence is disabled or in unit tests."""

    def __init__(self) -> None:
        self._rejected: dict[str, str] = {}

    def load_rejected_ids(self) -> set[str]:
        return set(self._rejected.keys())

    def mark_rejected(self, arxiv_id: str, reason: str = "") -> None:
        if arxiv_id:
            self._rejected[arxiv_id] = reason

    def is_rejected(self, arxiv_id: str) -> bool:
        return arxiv_id in self._rejected
