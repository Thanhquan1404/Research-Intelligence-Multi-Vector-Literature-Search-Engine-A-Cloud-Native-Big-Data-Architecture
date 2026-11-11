#!/usr/bin/env python3
"""Build the v0.3.2 nested-map JSON for an arXiv paper.

v0.3.2 vs v0.3.1:
  - _is_abstract_heading: fuzzy match (handles "ABSTRACT", "1. Abstract",
    "Abstract and Keywords", zero-width chars, trailing periods)
  - Post-pass: recursively removes any abstract-like subtree when
    front_matter.abstract is populated — belt-and-suspenders vs FIX 1
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Section:
    level: int
    heading: str
    content: str
    subsections: list["Section"] = field(default_factory=list)


_NUMBERING = re.compile(
    r"""^\s*
        (?:
            \d+(?:\.\d+)*\.?          |
            [IVXLC]+\.?
        )
        [\s.:)\-]+
    """,
    re.VERBOSE | re.IGNORECASE,
)


def strip_numbering(heading: str) -> str:
    return _NUMBERING.sub("", heading).strip()


# ── abstract detection (much more lenient) ─────────────────────
_ZW_CHARS = re.compile(r"[\u200b-\u200f\u2028-\u202f\ufeff]")


def _is_abstract_heading(heading: str) -> bool:
    h = _ZW_CHARS.sub("", heading)
    h = strip_numbering(h)
    h = h.strip().strip(".:-—–").lower()
    if not h:
        return False
    if h in {"abstract", "abstract and keywords"}:
        return True
    if h.startswith("abstract ") or h.startswith("abstract(") or h.startswith("abstract:"):
        return True
    if h.endswith(" abstract"):
        return True
    return False


# ── inline table extraction (from v0.3.1) ──────────────────────
_TABLE_ROW_MIN_LEN = 40
_TABLE_ROW_MIN_DIGITS_RATIO = 0.15
_TABLE_ROW_MIN_CELLS = 4
_TABLE_BLOCK_MIN_ROWS = 3


def _is_table_row(line: str) -> bool:
    s = line.strip()
    if len(s) < _TABLE_ROW_MIN_LEN:
        return False
    digits = sum(c.isdigit() for c in s)
    if digits / len(s) < _TABLE_ROW_MIN_DIGITS_RATIO:
        return False
    cells = [c for c in re.split(r"\s{2,}", s) if c.strip()]
    return len(cells) >= _TABLE_ROW_MIN_CELLS


def _extract_tables_from_text(text: str) -> tuple[str, list[dict]]:
    if not text:
        return text, []
    lines = text.split("\n")
    clean: list[str] = []
    tables: list[dict] = []
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        if len(buffer) >= _TABLE_BLOCK_MIN_ROWS:
            tables.append({
                "id": f"table_{len(tables) + 1}",
                "type": "table",
                "format": "text",
                "row_count": len(buffer),
                "content": "\n".join(buffer),
            })
            clean.append(f"[TABLE_{len(tables)}]")
        else:
            clean.extend(buffer)
        buffer = []

    for line in lines:
        if _is_table_row(line):
            buffer.append(line)
        else:
            flush()
            clean.append(line)
    flush()
    return "\n".join(clean), tables


def _count_tables(body: dict) -> int:
    total = 0
    for n in body.values():
        total += len(n.get("assets", []))
        total += _count_tables(n.get("subsections", {}))
    return total


# ── tree building ───────────────────────────────────────────────
def build_tree(flat: list[Section]) -> list[Section]:
    roots: list[Section] = []
    stack: list[Section] = []
    for node in flat:
        while stack and stack[-1].level >= node.level:
            stack.pop()
        if stack:
            stack[-1].subsections.append(node)
        else:
            roots.append(node)
        stack.append(node)
    return roots


def section_to_json(node: Section, *, id_prefix: str = "sec") -> tuple[str, dict]:
    key = node.heading.strip() or f"Untitled {id_prefix}"
    subsections_json: dict[str, dict] = {}
    for i, child in enumerate(node.subsections, start=1):
        child_key, child_json = section_to_json(child, id_prefix=f"{id_prefix}_{i}")
        subsections_json[child_key] = child_json
    clean_text, tables = _extract_tables_from_text(node.content.strip())
    return key, {
        "id": id_prefix,
        "heading": node.heading.strip(),
        "level": node.level,
        "knowledge": clean_text,
        "assets": tables,
        "subsections": subsections_json,
    }


# ── post-pass: recursively remove abstract subtrees ────────────
def _remove_abstract_subtrees(body: dict[str, dict]) -> dict[str, dict]:
    cleaned: dict[str, dict] = {}
    for key, node in body.items():
        heading = node.get("heading", key)
        if _is_abstract_heading(heading):
            continue
        node["subsections"] = _remove_abstract_subtrees(node.get("subsections", {}))
        cleaned[key] = node
    return cleaned


# ── main builder ───────────────────────────────────────────────
def build_arxiv_json(
    *,
    doc_id: str,
    title: str,
    authors: list[str],
    abstract: str,
    primary_category: str,
    sections: list[Section],
    references_raw: str = "",
    appendix_sections: list[Section] | None = None,
) -> dict[str, Any]:
    tree = build_tree(sections)

    abstract_filled = len((abstract or "").strip()) >= 100
    body: dict[str, dict] = {}
    body_counter = 0
    for node in tree:
        if abstract_filled and _is_abstract_heading(node.heading):
            continue
        body_counter += 1
        key, node_json = section_to_json(node, id_prefix=f"sec_{body_counter}")
        body[key] = node_json

    # Belt-and-suspenders: remove any abstract-like subtree that slipped through
    if abstract_filled:
        body = _remove_abstract_subtrees(body)

    back_matter: dict[str, Any] = {}
    if references_raw:
        back_matter["References"] = {
            "id": "sec_ref", "heading": "References", "level": -1,
            "knowledge": references_raw.strip(), "assets": [], "subsections": {},
        }
    if appendix_sections:
        appendix_tree = build_tree(appendix_sections)
        appendix_json: dict[str, dict] = {}
        for i, node in enumerate(appendix_tree, start=1):
            key, node_json = section_to_json(node, id_prefix=f"sec_A{i}")
            appendix_json[key] = node_json
        back_matter["Appendix"] = {
            "id": "sec_appendix", "heading": "Appendix", "level": -2,
            "knowledge": "", "assets": [], "subsections": appendix_json,
        }

    return {
        "doc_id": doc_id,
        "schema_version": "0.3.2-arxiv",
        "source": "arxiv",
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "front_matter": {
            "title": title.strip(),
            "authors": [
                {"position": i, "name": name.strip()}
                for i, name in enumerate(authors, start=1)
            ],
            "abstract": {
                "id": "sec_0", "heading": "Abstract", "level": 0,
                "knowledge": (abstract or "").strip(),
                "assets": [], "subsections": {},
            },
            "primary_category": primary_category,
        },
        "body": body,
        "back_matter": back_matter,
        "quality_gate": {
            "status": "accepted",
            "validation_reasons": [],
            "counts": {
                "sections": len(tree),
                "subsections": sum(len(n.subsections) for n in tree),
                "tables_extracted": _count_tables(body),
            },
        },
    }