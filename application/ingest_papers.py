"""Use case: discover recent arXiv AI papers and download their PDFs."""

from __future__ import annotations

from typing import Callable

from domain.models import IngestRecord, PaperMetadata
from domain.ports import (
    ArxivApiPort,
    DocumentRepositoryPort,
    PdfDownloaderPort,
    PdfExtractorPort,
)


class IngestPapersUseCase:
    """Discover arXiv papers across categories and download cached/fresh PDFs."""

    def __init__(
        self,
        api: ArxivApiPort,
        downloader: PdfDownloaderPort,
        repo: DocumentRepositoryPort,
        extractor: PdfExtractorPort | None = None,
    ) -> None:
        self._api = api
        self._downloader = downloader
        self._repo = repo
        self._extractor = extractor

    def discover(
        self,
        *,
        categories: list[str],
        limit: int,
        save: bool = True,
    ) -> list[PaperMetadata]:
        """Discover up to ``limit`` unique recent arXiv papers across ``categories``."""
        seen_ids: set[str] = set()
        discovered: list[PaperMetadata] = []
        for category in categories:
            if len(discovered) >= limit:
                break
            batch = self._api.discover_by_category(category, limit)
            for paper in batch:
                if paper.arxiv_id in seen_ids:
                    continue
                seen_ids.add(paper.arxiv_id)
                discovered.append(paper)
                if len(discovered) >= limit:
                    break
        if save:
            self._repo.save_discovered_papers(discovered)
        return discovered

    def download(
        self,
        papers: list[PaperMetadata],
        *,
        force_download: bool = False,
        save_text: bool = False,
        save_log: bool = True,
        on_progress: Callable[[int, int, IngestRecord], None] | None = None,
    ) -> list[IngestRecord]:
        """Download (or reuse cached) PDFs for ``papers`` and record ``access_log.json``."""
        records: list[IngestRecord] = []
        total = len(papers)
        for index, paper in enumerate(papers, start=1):
            rec = self._downloader.download_pdf(
                paper.arxiv_id,
                paper.document_url,
                force=force_download,
            )
            if (
                save_text
                and self._extractor is not None
                and rec.error is None
                and rec.raw_path
            ):
                from pathlib import Path

                text = self._extractor.extract_full_text(Path(rec.raw_path))
                self._repo.save_extracted_text(paper.arxiv_id, paper.document_url, text)
            records.append(rec)
            if on_progress is not None:
                on_progress(index, total, rec)

        if save_log:
            self._repo.save_access_log(records)
        return records

    def execute(
        self,
        *,
        categories: list[str],
        limit: int,
        discover_only: bool = False,
        download_only: bool = False,
        force_download: bool = False,
        save_text: bool = False,
        on_progress: Callable[[int, int, IngestRecord], None] | None = None,
    ) -> tuple[list[PaperMetadata], list[IngestRecord]]:
        """Run discovery and/or PDF download according to CLI workflow flags."""
        if download_only:
            papers = self._repo.load_discovered_papers()[:limit]
        else:
            papers = self.discover(categories=categories, limit=limit, save=True)

        if discover_only:
            return papers, []

        records = self.download(
            papers,
            force_download=force_download,
            save_text=save_text,
            save_log=True,
            on_progress=on_progress,
        )
        return papers, records
