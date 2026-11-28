"""Infrastructure adapter: PyArrow hierarchical paper Parquet serializer."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)

SECTION_STRUCT = pa.struct(
    [
        ("heading", pa.string()),
        ("level", pa.int32()),
        ("imrad_role", pa.string()),
        ("char_count", pa.int64()),
        ("content_sha1", pa.string()),
        ("text", pa.string()),
    ]
)

ARXIV_PAPER_PARQUET_SCHEMA = pa.schema(
    [
        ("arxiv_id", pa.string()),
        ("document_id", pa.string()),
        ("schema_version", pa.string()),
        ("title", pa.string()),
        ("abstract", pa.string()),
        ("authors", pa.list_(pa.string())),
        ("primary_category", pa.string()),
        ("all_categories", pa.list_(pa.string())),
        ("published_date", pa.string()),
        ("doi", pa.string()),
        ("journal_ref", pa.string()),
        ("total_chars", pa.int64()),
        ("body_sections_count", pa.int32()),
        ("quality_gate_status", pa.string()),
        ("validation_reasons", pa.list_(pa.string())),
        ("sections", pa.list_(SECTION_STRUCT)),
        ("extracted_at", pa.string()),
    ]
)


class PyArrowHierarchicalParquetSerializer(HierarchicalPaperParquetSerializerPort):
    """Serializes structured paper documents into Snappy-compressed Parquet tables."""

    def __init__(self, compression: str = "snappy") -> None:
        self._compression = compression
        self._schema = ARXIV_PAPER_PARQUET_SCHEMA

    def _flatten_sections(self, sections: Any) -> list[dict[str, Any]]:
        flattened: list[dict[str, Any]] = []
        if not sections:
            return flattened

        section_items = sections.values() if isinstance(sections, dict) else sections
        for sec in section_items:
            if not isinstance(sec, dict):
                continue
            text_val = str(sec.get("text") or sec.get("knowledge") or "")
            role_obj = sec.get("section_role")
            if isinstance(role_obj, dict):
                resolved_role = str(role_obj.get("canonical_role") or "unknown")
            elif isinstance(role_obj, str) and role_obj:
                resolved_role = role_obj
            else:
                resolved_role = str(sec.get("imrad_role", "unknown") or "unknown")
            flattened.append(
                {
                    "heading": str(sec.get("heading", "") or ""),
                    "level": int(sec.get("level", 1) or 1),
                    "imrad_role": resolved_role,
                    "char_count": int(sec.get("char_count", len(text_val)) or len(text_val)),
                    "content_sha1": str(sec.get("content_sha1", "") or ""),
                    "text": text_val,
                }
            )
            children = sec.get("children") or sec.get("subsections")
            if children:
                flattened.extend(self._flatten_sections(children))
        return flattened

    def serialize_document(self, document: dict[str, Any]) -> bytes:
        """Convert document dictionary into columnar Apache Parquet bytes."""
        front_matter = document.get("front_matter", {}) or {}
        authors_raw = front_matter.get("authors", []) or []
        authors = [
            a.get("name", "") if isinstance(a, dict) else str(a)
            for a in authors_raw
            if a
        ]

        abstract_val = front_matter.get("abstract", "")
        if isinstance(abstract_val, dict):
            abstract_text = str(abstract_val.get("knowledge", "") or "")
        else:
            abstract_text = str(abstract_val or "")

        gate = document.get("quality_gate", {}) or {}
        gate_metrics = gate.get("metrics", {}) or {}
        reasons = [str(r) for r in gate.get("validation_reasons", []) or []]

        body = document.get("body", []) or []
        flattened_sections = self._flatten_sections(body)

        raw_doc_id = str(document.get("doc_id") or document.get("document_id") or "")
        parsed_id = (
            raw_doc_id[len("arxiv_"):]
            if raw_doc_id.startswith("arxiv_")
            else raw_doc_id.replace("arxiv:", "")
        )
        resolved_arxiv_id = str(
            document.get("native_id")
            or document.get("arxiv_id")
            or front_matter.get("arxiv_id")
            or parsed_id
            or ""
        )

        record_data = {
            "arxiv_id": [resolved_arxiv_id],
            "document_id": [str(document.get("document_id") or raw_doc_id or resolved_arxiv_id)],
            "schema_version": [str(document.get("schema_version", "0.3.2") or "0.3.2")],
            "title": [str(front_matter.get("title", "") or "")],
            "abstract": [abstract_text],
            "authors": [authors],
            "primary_category": [str(front_matter.get("primary_category", "") or "")],
            "all_categories": [
                [str(c) for c in (front_matter.get("all_categories", []) or [])]
            ],
            "published_date": [str(front_matter.get("published_date", "") or "")],
            "doi": [str(front_matter.get("doi", "") or "")],
            "journal_ref": [str(front_matter.get("journal_ref", "") or "")],
            "total_chars": [int(gate_metrics.get("total_chars", 0) or 0)],
            "body_sections_count": [int(gate_metrics.get("body_sections", len(flattened_sections)) or len(flattened_sections))],
            "quality_gate_status": [str(gate.get("status", "unknown") or "unknown")],
            "validation_reasons": [reasons],
            "sections": [flattened_sections],
            "extracted_at": [datetime.now(timezone.utc).isoformat()],
        }

        table = pa.Table.from_pydict(record_data, schema=self._schema)
        sink = io.BytesIO()
        pq.write_table(table, sink, compression=self._compression)
        return sink.getvalue()

    def deserialize_document(self, parquet_bytes: bytes) -> dict[str, Any]:
        """Read Parquet bytes into a document dictionary."""
        source = io.BytesIO(parquet_bytes)
        table = pq.read_table(source)
        dict_data = table.to_pydict()
        first_row = {k: v[0] for k, v in dict_data.items()}
        return first_row
