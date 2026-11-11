"""Use case: verify arXiv Atom API reachability and persist health check."""

from __future__ import annotations

from typing import Any

from domain.ports import ArxivApiPort, DocumentRepositoryPort


class CheckHealthUseCase:
    """Verify upstream arXiv Atom API health and save a health report."""

    def __init__(
        self,
        api: ArxivApiPort,
        repo: DocumentRepositoryPort,
    ) -> None:
        self._api = api
        self._repo = repo

    def execute(self, *, save: bool = True) -> dict[str, Any]:
        """Run connectivity check against arXiv and persist ``health_check.json``."""
        result = self._api.check_connectivity()
        if save:
            self._repo.save_health_report([result])
        return result
