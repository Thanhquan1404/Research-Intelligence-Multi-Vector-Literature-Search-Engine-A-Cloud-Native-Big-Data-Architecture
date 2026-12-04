"""Infrastructure adapter: bounded 5-10 MB chunked reader for Kaggle arXiv CSV."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from src.domain.entities.arxiv_paper_metadata import PaperMetadata
from src.domain.ports.kaggle_csv_paper_stream_port import KaggleCsvPaperStreamPort
from src.shared.kaggle_arxiv_id_normalizer import (
    normalize_kaggle_arxiv_id,
    parse_kaggle_authors,
)

_MIN_CHUNK_BYTES = 5 * 1024 * 1024
_MAX_CHUNK_BYTES = 10 * 1024 * 1024


class ChunkedKaggleCsvPaperReaderAdapter(KaggleCsvPaperStreamPort):
    """Streams Kaggle arXiv CSV in bounded 5-10 MB RAM chunks without full-file load."""

    def __init__(
        self,
        csv_path: str | Path = "kaggle/arXiv_scientific_dataset.csv",
        pdf_url_template: str = "https://arxiv.org/pdf/{id}.pdf",
    ) -> None:
        self._csv_path = Path(csv_path)
        self._pdf_url_template = pdf_url_template

    def stream_chunks(
        self,
        *,
        chunk_size_bytes: int = 8 * 1024 * 1024,
        categories: list[str] | None = None,
        start_byte_offset: int = 0,
    ) -> Iterator[tuple[list[PaperMetadata], int]]:
        """Yield (papers_in_chunk, next_byte_offset) in 5-10 MB RAM-bounded slices."""
        if not self._csv_path.exists():
            raise FileNotFoundError(f"Kaggle CSV dataset not found: {self._csv_path}")

        bounded_chunk_bytes = max(_MIN_CHUNK_BYTES, min(_MAX_CHUNK_BYTES, int(chunk_size_bytes)))
        allowed_cats = {c.strip() for c in (categories or []) if c and c.strip()}

        with self._csv_path.open("rb") as fb:
            header_raw = fb.readline()
            if not header_raw:
                return
            header_cols = next(csv.reader([header_raw.decode("utf-8", errors="replace")]))
            col_idx = {name.strip(): idx for idx, name in enumerate(header_cols)}
            if "id" not in col_idx:
                raise ValueError(f"Required 'id' column not found in CSV header: {header_cols}")

            header_end = fb.tell()
            resume_pos = max(header_end, int(start_byte_offset))
            fb.seek(resume_pos)

            def _line_iter() -> Iterator[str]:
                while True:
                    raw = fb.readline()
                    if not raw:
                        break
                    yield raw.decode("utf-8", errors="replace")

            reader = csv.reader(_line_iter())
            chunk_papers: list[PaperMetadata] = []
            chunk_start_pos = resume_pos

            id_i = col_idx["id"]
            title_i = col_idx.get("title")
            cat_code_i = col_idx.get("category_code")
            cat_i = col_idx.get("category")
            authors_i = col_idx.get("authors")
            summary_i = col_idx.get("summary")

            for row in reader:
                if len(row) <= id_i:
                    continue
                norm_id = normalize_kaggle_arxiv_id(row[id_i])
                if not norm_id:
                    continue

                primary_cat = ""
                if cat_code_i is not None and cat_code_i < len(row):
                    primary_cat = row[cat_code_i].strip()
                elif cat_i is not None and cat_i < len(row):
                    primary_cat = row[cat_i].strip()

                if allowed_cats and primary_cat not in allowed_cats:
                    continue

                title = (
                    " ".join(row[title_i].split())
                    if title_i is not None and title_i < len(row)
                    else ""
                )
                abstract = (
                    " ".join(row[summary_i].split())
                    if summary_i is not None and summary_i < len(row)
                    else ""
                )
                authors = (
                    parse_kaggle_authors(row[authors_i])
                    if authors_i is not None and authors_i < len(row)
                    else []
                )

                chunk_papers.append(
                    PaperMetadata(
                        arxiv_id=norm_id,
                        title=title,
                        abstract=abstract,
                        authors=authors,
                        primary_category=primary_cat or "general",
                        all_categories=[primary_cat] if primary_cat else [],
                        document_url=self._pdf_url_template.format(id=norm_id),
                    )
                )

                cur_pos = fb.tell()
                if (cur_pos - chunk_start_pos) >= bounded_chunk_bytes:
                    yield chunk_papers, cur_pos
                    chunk_papers = []
                    chunk_start_pos = cur_pos

            if chunk_papers:
                yield chunk_papers, fb.tell()
