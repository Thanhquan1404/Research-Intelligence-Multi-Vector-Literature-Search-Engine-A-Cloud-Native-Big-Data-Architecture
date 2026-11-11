"""arXiv PDF binary downloader adapter with cache reuse and magic-byte validation."""

from __future__ import annotations

import time
from pathlib import Path

import requests

from domain.models import IngestRecord
from shared.config import Settings
from shared.text_utils import sha1_digest, slugify


class ArxivPdfFetcher:
    """HTTP downloader implementing ``PdfDownloaderPort``."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _find_cached_pdf(self, arxiv_id: str, target_path: Path) -> Path | None:
        if target_path.exists() and target_path.stat().st_size > 4:
            if target_path.read_bytes()[:4] == b"%PDF":
                return target_path
        slug = slugify(arxiv_id)
        for candidate in sorted(self._settings.raw_dir.glob(f"arxiv_{slug}_*.pdf")):
            if candidate.stat().st_size > 4 and candidate.read_bytes()[:4] == b"%PDF":
                return candidate
        return None

    def download_pdf(
        self,
        arxiv_id: str,
        pdf_url: str,
        *,
        force: bool = False,
    ) -> IngestRecord:
        """Download or reuse a validated PDF binary for ``arxiv_id``."""
        self._settings.raw_dir.mkdir(parents=True, exist_ok=True)
        resolved_url = pdf_url or self._settings.arxiv_pdf_template.format(id=arxiv_id)
        dest_path = (
            self._settings.raw_dir
            / f"arxiv_{slugify(arxiv_id)}_{sha1_digest(resolved_url)}.pdf"
        )

        if not force:
            cached = self._find_cached_pdf(arxiv_id, dest_path)
            if cached is not None:
                return IngestRecord(
                    native_id=arxiv_id,
                    document_url=resolved_url,
                    status=200,
                    error=None,
                    raw_path=str(cached),
                    bytes_size=cached.stat().st_size,
                    source="arxiv",
                )

        record = IngestRecord(
            native_id=arxiv_id,
            document_url=resolved_url,
            source="arxiv",
        )
        try:
            resp = requests.get(
                resolved_url,
                timeout=self._settings.pdf_timeout,
                allow_redirects=True,
                headers={"User-Agent": self._settings.user_agent},
            )
            record.status = resp.status_code
            resp.raise_for_status()
            if not resp.content.startswith(b"%PDF"):
                raise ValueError("response is not a PDF (likely a redirect or challenge page)")

            dest_path.write_bytes(resp.content)
            record.raw_path = str(dest_path)
            record.bytes_size = len(resp.content)
        except Exception as exc:
            record.error = f"{type(exc).__name__}: {exc}"
        finally:
            time.sleep(self._settings.arxiv_sleep_seconds)

        return record
