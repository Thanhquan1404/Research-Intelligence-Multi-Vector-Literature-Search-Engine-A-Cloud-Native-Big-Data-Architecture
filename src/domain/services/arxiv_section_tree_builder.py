"""Pure domain logic for building the ``v0.3.2-arxiv`` nested section tree.

Migrated from the verified ``v0.3.2-arxiv`` section-tree builder plus pure
fallback rules for abstract, references, and line-level heading detection.
Contains zero external I/O.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Iterator

from src.domain.entities.hierarchical_paper_section import Section
from src.shared.paper_text_normalizer import norm_text

SCHEMA_VERSION = "0.3.2-arxiv"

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

_ZW_CHARS = re.compile(r"[\u200b-\u200f\u2028-\u202f\ufeff]")

# Inline table extraction thresholds
_TABLE_ROW_MIN_LEN = 40
_TABLE_ROW_MIN_DIGITS_RATIO = 0.15
_TABLE_ROW_MIN_CELLS = 4
_TABLE_BLOCK_MIN_ROWS = 3

# Boundary heading patterns for plain-text fallback extraction
_TEXT_HEAD_NUM = re.compile(r"^(\d+(?:\.\d+){0,3})\.?\s+[A-Z][A-Za-z]")
_TEXT_HEAD_NAMES = {
    "introduction", "related work", "background", "methods", "method",
    "approach", "experiments", "experiment", "results", "result",
    "discussion", "conclusion", "conclusions", "limitations", "future work",
    "references", "bibliography", "acknowledgments", "acknowledgements",
    "appendix", "appendices", "abstract", "evaluation", "analysis",
    "preliminaries", "summary", "observations", "findings",
}


def strip_numbering(heading: str) -> str:
    """Remove leading numeric or Roman section numbering from a heading."""
    return _NUMBERING.sub("", heading).strip()


def walk_sections(body: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Yield every section node in ``body`` via depth-first traversal."""
    for node in body.values():
        yield node
        yield from walk_sections(node.get("subsections", {}))


def is_abstract_heading(heading: str) -> bool:
    """Return True if ``heading`` denotes an Abstract section."""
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


def is_text_heading(lines: list[str], index: int) -> bool:
    """Return True if ``lines[index]`` looks like a standalone section boundary."""
    if index < 0 or index >= len(lines):
        return False
    s = lines[index].strip()
    if not (3 <= len(s) <= 100):
        return False
    if norm_text(s) in _TEXT_HEAD_NAMES:
        return True
    return bool(_TEXT_HEAD_NUM.match(s))


def _is_table_row(line: str) -> bool:
    s = line.strip()
    if len(s) < _TABLE_ROW_MIN_LEN:
        return False
    digits = sum(c.isdigit() for c in s)
    if digits / len(s) < _TABLE_ROW_MIN_DIGITS_RATIO:
        return False
    cells = [c for c in re.split(r"\s{2,}", s) if c.strip()]
    return len(cells) >= _TABLE_ROW_MIN_CELLS


def extract_tables_from_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Separate dense tabular blocks into structured table asset dicts."""
    if not text:
        return text, []
    lines = text.split("\n")
    clean: list[str] = []
    tables: list[dict[str, Any]] = []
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


def count_tables(body: dict[str, Any]) -> int:
    """Recursively count extracted table assets across a serialized section tree."""
    total = 0
    for node in body.values():
        total += len(node.get("assets", []))
        total += count_tables(node.get("subsections", {}))
    return total


def build_tree(flat: list[Section]) -> list[Section]:
    """Nest a flat list of ``Section`` objects according to heading ``level``."""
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


def section_to_json(node: Section, *, id_prefix: str = "sec") -> tuple[str, dict[str, Any]]:
    """Serialize a ``Section`` node and its descendants into the ``v0.3.2`` dict shape."""
    key = node.heading.strip() or f"Untitled {id_prefix}"
    subsections_json: dict[str, dict[str, Any]] = {}
    for i, child in enumerate(node.subsections, start=1):
        child_key, child_json = section_to_json(child, id_prefix=f"{id_prefix}_{i}")
        subsections_json[child_key] = child_json
    clean_text, tables = extract_tables_from_text(node.content.strip())
    return key, {
        "id": id_prefix,
        "heading": node.heading.strip(),
        "level": node.level,
        "knowledge": clean_text,
        "assets": tables,
        "subsections": subsections_json,
    }


def remove_abstract_subtrees(body: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Recursively drop any abstract-like subtree from ``body``."""
    cleaned: dict[str, dict[str, Any]] = {}
    for key, node in body.items():
        heading = node.get("heading", key)
        if is_abstract_heading(heading):
            continue
        node["subsections"] = remove_abstract_subtrees(node.get("subsections", {}))
        cleaned[key] = node
    return cleaned


def extract_abstract_from_pdf_text(full_text: str) -> str:
    """Fallback abstract extraction from the first 200 lines of PDF text."""
    lines = full_text.split("\n")
    for i, line in enumerate(lines[:200]):
        if norm_text(line) == "abstract":
            chunks: list[str] = []
            total = 0
            for j in range(i + 1, min(i + 60, len(lines))):
                ln = lines[j].strip()
                if not ln:
                    continue
                if is_text_heading(lines, j):
                    break
                chunks.append(ln)
                total += len(ln)
                if total > 3000:
                    break
            return " ".join(chunks).strip()
    return ""


def extract_references_raw(full_text: str) -> str:
    """Fallback extraction of raw bibliography block from extracted PDF text."""
    match = re.search(
        r"(?m)^\s*(?:\d+\.?\s+)?(?:References|Bibliography|REFERENCES|"
        r"Works\s+Cited|Literature\s+Cited)\s*:?\s*$",
        full_text,
    )
    if not match:
        return ""
    start = match.end()
    nxt = re.search(
        r"(?m)^\s*(?:\d+\.?\s+)?(?:Appendix|Supplementary|Acknowledge?ments?|"
        r"Reproducibility|Ethics|Funding)\b",
        full_text[start:],
        re.IGNORECASE,
    )
    end = start + nxt.start() if nxt else len(full_text)
    return full_text[start:end].strip()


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
    ingested_at: str | None = None,
) -> dict[str, Any]:
    """Assemble the complete ``v0.3.2-arxiv`` structured JSON document."""
    tree = build_tree(sections)

    abstract_filled = len((abstract or "").strip()) >= 100
    body: dict[str, dict[str, Any]] = {}
    body_counter = 0
    for node in tree:
        if abstract_filled and is_abstract_heading(node.heading):
            continue
        body_counter += 1
        key, node_json = section_to_json(node, id_prefix=f"sec_{body_counter}")
        body[key] = node_json

    if abstract_filled:
        body = remove_abstract_subtrees(body)

    back_matter: dict[str, Any] = {}
    if references_raw:
        back_matter["References"] = {
            "id": "sec_ref",
            "heading": "References",
            "level": -1,
            "knowledge": references_raw.strip(),
            "assets": [],
            "subsections": {},
        }
    if appendix_sections:
        appendix_tree = build_tree(appendix_sections)
        appendix_json: dict[str, dict[str, Any]] = {}
        for i, node in enumerate(appendix_tree, start=1):
            key, node_json = section_to_json(node, id_prefix=f"sec_A{i}")
            appendix_json[key] = node_json
        back_matter["Appendix"] = {
            "id": "sec_appendix",
            "heading": "Appendix",
            "level": -2,
            "knowledge": "",
            "assets": [],
            "subsections": appendix_json,
        }

    return {
        "doc_id": doc_id,
        "schema_version": SCHEMA_VERSION,
        "source": "arxiv",
        "ingested_at": ingested_at or datetime.now(timezone.utc).isoformat(),
        "front_matter": {
            "title": title.strip(),
            "authors": [
                {"position": i, "name": name.strip()}
                for i, name in enumerate(authors, start=1)
            ],
            "abstract": {
                "id": "sec_0",
                "heading": "Abstract",
                "level": 0,
                "knowledge": (abstract or "").strip(),
                "assets": [],
                "subsections": {},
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
                "tables_extracted": count_tables(body),
            },
        },
    }
