"""Infrastructure repository adapter: prints paper vectors and semantic chunks to console."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort
from src.shared.vector_cosine_math import l2_norm


class ConsolePrintPaperVectorRepository(PaperVectorRepositoryPort):
    """Local offline repository printing vector representations and metrics to console."""

    def __init__(
        self,
        console: Console | None = None,
        save_json: bool = True,
        output_dir: Path | None = None,
    ) -> None:
        self._console = console or Console()
        self._save_json = save_json
        self._output_dir = output_dir or Path("data/arxiv_processing")
        self._stored_records: dict[str, PaperVectorRecord] = {}

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        """Print formatted vector summary to terminal and optionally write local JSON."""
        self._stored_records[record.arxiv_id] = record

        # Build Rich Table for Paper Representation
        table = Table(
            title=f"🔬 Vector Representation: arXiv:{record.arxiv_id}",
            header_style="bold cyan",
        )
        table.add_column("Vector Type", style="bold green", width=22)
        table.add_column("Dim", justify="right", width=6)
        table.add_column("L2 Norm", justify="right", width=10)
        table.add_column("Sample Floats (First 5)", style="dim")

        def _format_sample(vec: list[float]) -> str:
            if not vec:
                return "[]"
            sample_str = ", ".join(f"{x:+.4f}" for x in vec[:5])
            return f"[{sample_str}, ...]"

        norm_paper = l2_norm(record.paper_vector)
        norm_abs = l2_norm(record.abstract_vector)

        table.add_row(
            "Paper Vector (Fused)",
            str(len(record.paper_vector)),
            f"{norm_paper:.4f}",
            _format_sample(record.paper_vector),
        )
        table.add_row(
            "Abstract Vector",
            str(len(record.abstract_vector)),
            f"{norm_abs:.4f}",
            _format_sample(record.abstract_vector),
        )
        if record.method_vector is not None:
            norm_method = l2_norm(record.method_vector)
            table.add_row(
                f"Method Vector ({record.chunk_count} chunks)",
                str(len(record.method_vector)),
                f"{norm_method:.4f}",
                _format_sample(record.method_vector),
            )
        else:
            table.add_row(
                "Method Vector (0 chunks)",
                "-",
                "None",
                "[dim italic]SKIPPED: Text Gate (<50 tokens or low density)[/dim italic]",
            )

        self._console.print(table)

        # Print chunks table if present
        if record.chunks:
            chunk_table = Table(
                title=f"📑 Semantic Chunks for arXiv:{record.arxiv_id}",
                header_style="bold magenta",
            )
            chunk_table.add_column("#", justify="right", width=4)
            chunk_table.add_column("Heading", width=28)
            chunk_table.add_column("Tokens", justify="right", width=8)
            chunk_table.add_column("L2 Norm", justify="right", width=10)
            chunk_table.add_column("Excerpt Preview", style="italic")

            for c in record.chunks:
                norm_c = l2_norm(c.vector)
                excerpt = (
                    c.chunk_text[:65] + "..."
                    if len(c.chunk_text) > 65
                    else c.chunk_text
                )
                chunk_table.add_row(
                    str(c.chunk_index),
                    c.section_heading or "Method Section",
                    str(c.token_count),
                    f"{norm_c:.4f}",
                    excerpt,
                )
            self._console.print(chunk_table)

        # Optionally save vectors.json locally
        if self._save_json:
            paper_dir = self._output_dir / record.arxiv_id
            if paper_dir.exists() and paper_dir.is_dir():
                target_file = paper_dir / "vectors.json"
                target_file.write_text(
                    json.dumps(record.to_dict(), indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        return arxiv_id in self._stored_records

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        return self._stored_records.get(arxiv_id)

    def search_similar_papers(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []

    def search_similar_chunks(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        return []
