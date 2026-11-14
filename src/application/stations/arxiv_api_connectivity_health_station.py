"""Pipeline Station 1: Checks arXiv Atom API reachability and records health_check.json."""

from __future__ import annotations

from typing import Any

from src.application.stations.pipeline_station_protocol import StationResult
from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.repositories.arxiv_paper_repository_port import DocumentRepositoryPort


class ArxivApiConnectivityHealthStation:
    """Station checking upstream arXiv Atom API reachability."""

    def __init__(
        self,
        api: ArxivApiPort,
        repo: DocumentRepositoryPort,
        save_report: bool = True,
    ) -> None:
        self._api = api
        self._repo = repo
        self._save_report = save_report

    @property
    def station_name(self) -> str:
        return "health_check"

    def execute(self) -> StationResult:
        """Run connectivity check against arXiv and persist health report."""
        result: dict[str, Any] = self._api.check_connectivity()
        if self._save_report:
            self._repo.save_health_report([result])

        status = "OK" if result.get("status") == "OK" else "FAIL"
        return StationResult(
            station_name=self.station_name,
            status=status,
            details=result,
            error=result.get("detail") if status == "FAIL" else None,
        )
