"""Infrastructure adapter: retrieves paper candidates directly from local filesystem parquet/json lake."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.shared.vector_cosine_math import cosine_distance, cosine_similarity


class LocalFilesystemMultiVectorRetrieverAdapter(MultiVectorPaperRetrieverPort):
    """Retrieves and ranks paper candidates directly from data/arxiv_processing without PostgreSQL.

    Reads pre-computed vectors from vectors.json and paper structure from v0.3.json.
    Enables low-memory offline testing and rich TUI benchmarking on 10-30 papers without OOM risk.
    """

    def __init__(self, processing_dir: Path | str = "data/arxiv_processing") -> None:
        self._processing_dir = Path(processing_dir)
        self._cached_records: list[dict[str, Any]] | None = None

    def _load_records(self) -> list[dict[str, Any]]:
        """Load and cache local paper records from data/arxiv_processing."""
        if self._cached_records is not None:
            return self._cached_records

        records: list[dict[str, Any]] = []
        if not self._processing_dir.exists():
            self._cached_records = records
            return records

        for paper_dir in sorted(self._processing_dir.iterdir()):
            if not paper_dir.is_dir():
                continue
            vectors_file = paper_dir / "vectors.json"
            v03_file = paper_dir / "v0.3.json"

            if not vectors_file.exists():
                continue

            try:
                vec_data = json.loads(vectors_file.read_text(encoding="utf-8"))
                arxiv_id = vec_data.get("arxiv_id", paper_dir.name)
                title = vec_data.get("title", "")
                primary_category = vec_data.get("primary_category", "cs.AI")
                abstract_vector = vec_data.get("abstract_vector", [])
                method_vector = vec_data.get("method_vector")

                # Extract abstract text and method summary from v0.3.json if available
                abstract_text = ""
                method_summary = ""
                if v03_file.exists():
                    try:
                        v03_data = json.loads(v03_file.read_text(encoding="utf-8"))
                        front_matter = v03_data.get("front_matter", {})
                        if not title and front_matter.get("title"):
                            title = front_matter.get("title")

                        abs_obj = front_matter.get("abstract")
                        if isinstance(abs_obj, dict):
                            abstract_text = abs_obj.get("knowledge", "")
                        elif isinstance(abs_obj, str):
                            abstract_text = abs_obj

                        # Look for methods section in body
                        body = v03_data.get("body", {})
                        for sec in body.values():
                            if isinstance(sec, dict) and "method" in sec.get("heading", "").lower():
                                method_summary = sec.get("knowledge", "")[:500]
                                break
                    except Exception:
                        pass

                # Fallback to chunk text for method summary if absent
                chunks = vec_data.get("chunks", [])
                if not method_summary and chunks:
                    method_summary = chunks[0].get("chunk_text", "")[:500]

                records.append({
                    "arxiv_id": arxiv_id,
                    "title": title or f"arXiv:{arxiv_id}",
                    "primary_category": primary_category,
                    "abstract_text": abstract_text,
                    "method_summary": method_summary,
                    "abstract_vector": abstract_vector,
                    "method_vector": method_vector,
                })
            except Exception:
                continue

        self._cached_records = records
        return records

    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Rank local papers by abstract_vector cosine distance."""
        records = self._load_records()
        scored: list[tuple[float, dict[str, Any]]] = []

        for r in records:
            abs_vec = r.get("abstract_vector")
            if abs_vec and len(abs_vec) == len(query_vector):
                dist = cosine_distance(query_vector, abs_vec)
                scored.append((dist, r))

        # Sort ascending by distance (closest first)
        scored.sort(key=lambda x: x[0])

        candidates: list[MultiVectorSearchCandidate] = []
        for dist, r in scored[:limit]:
            candidates.append(
                MultiVectorSearchCandidate(
                    arxiv_id=r["arxiv_id"],
                    title=r["title"],
                    abstract_text=r["abstract_text"],
                    primary_category=r["primary_category"],
                    method_summary=r["method_summary"],
                    dense_abstract_distance=dist,
                )
            )
        return candidates

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Rank local papers by method_vector cosine distance."""
        records = self._load_records()
        scored: list[tuple[float, dict[str, Any]]] = []

        for r in records:
            meth_vec = r.get("method_vector")
            if meth_vec and len(meth_vec) == len(query_vector):
                dist = cosine_distance(query_vector, meth_vec)
                scored.append((dist, r))

        scored.sort(key=lambda x: x[0])

        candidates: list[MultiVectorSearchCandidate] = []
        for dist, r in scored[:limit]:
            candidates.append(
                MultiVectorSearchCandidate(
                    arxiv_id=r["arxiv_id"],
                    title=r["title"],
                    abstract_text=r["abstract_text"],
                    primary_category=r["primary_category"],
                    method_summary=r["method_summary"],
                    dense_method_distance=dist,
                )
            )
        return candidates

    def search_by_text_bm25(
        self, query_text: str, limit: int = 10
    ) -> list[MultiVectorSearchCandidate]:
        """Rank local papers using lightweight lexical token overlap on title + abstract."""
        records = self._load_records()
        query_terms = set(query_text.lower().split())
        scored: list[tuple[float, dict[str, Any]]] = []

        for r in records:
            doc_text = f"{r['title']} {r['abstract_text']}".lower()
            doc_tokens = set(doc_text.split())
            if not doc_tokens:
                continue

            matches = sum(1 for term in query_terms if term in doc_text)
            # Jaccard-like lexical scoring
            score = float(matches) / float(len(query_terms)) if query_terms else 0.0
            if score > 0.0:
                scored.append((score, r))

        # Sort descending by match score
        scored.sort(key=lambda x: x[0], reverse=True)

        candidates: list[MultiVectorSearchCandidate] = []
        for score, r in scored[:limit]:
            candidates.append(
                MultiVectorSearchCandidate(
                    arxiv_id=r["arxiv_id"],
                    title=r["title"],
                    abstract_text=r["abstract_text"],
                    primary_category=r["primary_category"],
                    method_summary=r["method_summary"],
                    sparse_score=score,
                )
            )
        return candidates
