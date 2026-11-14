"""Pipeline Station 2: Discovers arXiv paper metadata via Atom feeds and downloads PDFs."""

from __future__ import annotations

from typing import Callable

from src.application.stations.pipeline_station_protocol import StationResult
from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.entities.paper_download_record import IngestRecord
from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.arxiv_pdf_downloader_port import PdfDownloaderPort
from src.domain.repositories.arxiv_paper_repository_port import DocumentRepositoryPort


class ArxivPaperIngestionStation:
    """Station discovering arXiv papers across categories and downloading PDFs."""

    def __init__(
        self,
        api: ArxivApiPort,
        downloader: PdfDownloaderPort,
        repo: DocumentRepositoryPort,
        categories: list[str] | None = None,
        limit: int = 30,
        force_download: bool = False,
        discover_only: bool = False,
        download_only: bool = False,
        on_progress: Callable[[int, int, IngestRecord], None] | None = None,
    ) -> None:
        self._api = api
        self._downloader = downloader
        self._repo = repo
        self._categories = categories or ["cs.AI", "cs.LG", "cs.CL"]
        self._limit = limit
        self._force_download = force_download
        self._discover_only = discover_only
        self._download_only = download_only
        self._on_progress = on_progress

    @property
    def station_name(self) -> str:
        return "ingest"

    def discover(self, *, save: bool = True) -> list[PaperMetadata]:
        """Discover up to limit unique recent arXiv papers across configured categories."""
        seen_ids: set[str] = set()
        discovered: list[PaperMetadata] = []
        for category in self._categories:
            if len(discovered) >= self._limit:
                break
            batch = self._api.discover_by_category(category, self._limit)
            for paper in batch:
                if paper.arxiv_id in seen_ids:
                    continue
                seen_ids.add(paper.arxiv_id)
                discovered.append(paper)
                if len(discovered) >= self._limit:
                    break
        if save:
            self._repo.save_discovered_papers(discovered)
        return discovered

    def download(
        self,
        papers: list[PaperMetadata],
        *,
        save_log: bool = True,
    ) -> list[IngestRecord]:
        """Download or reuse cached PDFs for papers and record access_log.json."""
        records: list[IngestRecord] = []
        total = len(papers)
        for index, paper in enumerate(papers, start=1):
            rec = self._downloader.download_pdf(
                paper.arxiv_id,
                paper.document_url,
                force=self._force_download,
            )
            records.append(rec)
            if self._on_progress is not None:
                self._on_progress(index, total, rec)

        if save_log:
            self._repo.save_access_log(records)
        return records

    def execute(self) -> StationResult:
        """Execute discovery and/or PDF downloading."""
        if self._download_only:
            papers = self._repo.load_discovered_papers()[: self._limit]
        else:
            papers = self.discover(save=True)

        if self._discover_only:
            return StationResult(
                station_name=self.station_name,
                status="OK",
                details={
                    "discovered_count": len(papers),
                    "downloaded_count": 0,
                    "papers": papers,
                    "records": [],
                },
            )

        records = self.download(papers, save_log=True)
        failed_count = sum(1 for r in records if r.error is not None)
        status = "OK" if failed_count == 0 else ("WARNING" if failed_count < len(records) else "FAIL")

        return StationResult(
            station_name=self.station_name,
            status=status,
            details={
                "discovered_count": len(papers),
                "downloaded_count": len(records),
                "failed_count": failed_count,
                "papers": papers,
                "records": records,
            },
        )
