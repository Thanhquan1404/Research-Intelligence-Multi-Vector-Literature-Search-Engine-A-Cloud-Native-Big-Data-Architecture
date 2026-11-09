#!/usr/bin/env python3
"""Build the v0.3 nested-map JSON for an arXiv paper.

Input is a list of (level, heading, content) tuples, where level follows
LaTeX convention:
    0 = abstract / front matter
    1 = \\section
    2 = \\subsection
    3 = \\subsubsection
    -1 = references
    -2 = appendix

This mirrors what a LaTeX parser such as latex2json produces[reference:3]:
sections become semantic tokens, and hierarchy is reconstructed from
\\section / \\subsection / \\subsubsection nesting.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ── 1. Input shape ───────────────────────────────────────────────────
@dataclass
class Section:
    level: int
    heading: str
    content: str
    subsections: list["Section"] = field(default_factory=list)


# ── 2. Numbering regex (arXiv LaTeX headers) ────────────────────────
_NUMBERING = re.compile(
    r"""^\s*
        (?:
            \d+(?:\.\d+)*\.?          |   # 1, 2.1, 3.1.4
            [IVXLC]+\.?                    # I, IV.
        )
        [\s.:)\-]+
    """,
    re.VERBOSE | re.IGNORECASE,
)


def strip_numbering(heading: str) -> str:
    """Return the heading without its section number."""
    return _NUMBERING.sub("", heading).strip()


def build_tree(flat: list[Section]) -> list[Section]:
    """Turn a flat pre-order list into a proper nested tree.

    latex2json does this by tracking a stack of parent sections[reference:4].
    """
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


# ── 3. JSON node builder ────────────────────────────────────────────
def section_to_json(node: Section, *, id_prefix: str = "sec") -> tuple[str, dict]:
    """Return (heading_key, json_node) recursively."""
    key = node.heading.strip() or f"Untitled {id_prefix}"
    child_ids: list[str] = []
    subsections_json: dict[str, dict] = {}

    for i, child in enumerate(node.subsections, start=1):
        child_key, child_json = section_to_json(
            child, id_prefix=f"{id_prefix}_{i}"
        )
        subsections_json[child_key] = child_json
        child_ids.append(child_json["id"])

    return key, {
        "id": id_prefix,
        "heading": node.heading.strip(),
        "level": node.level,
        "knowledge": node.content.strip(),
        "assets": [],                 # filled by a later extraction pass
        "subsections": subsections_json,
    }


# ── 4. Top-level document assembler ─────────────────────────────────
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
    """Assemble the full v0.3 record for one arXiv paper."""

    tree = build_tree(sections)
    body: dict[str, dict] = {}
    for i, node in enumerate(tree, start=1):
        key, node_json = section_to_json(node, id_prefix=f"sec_{i}")
        body[key] = node_json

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
        appendix_json: dict[str, dict] = {}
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
        "schema_version": "0.3.0-arxiv",
        "source": "arxiv",
        "ingested_at": datetime.now(timezone.utc).isoformat(),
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
                "knowledge": abstract.strip(),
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
            },
        },
    }


# ── 5. Demo ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Illustrative arXiv-style section stream. In production this comes
    # from a LaTeX parser reading the arXiv source tarball.
    flat = [
        Section(1, "1. Introduction", "Recent advances in LLMs have enabled..."),
        Section(1, "2. Related Work",
                "Evolutionary algorithms have long been applied..."),
        Section(2, "2.1 Evolutionary Algorithms", "..."),
        Section(2, "2.2 LLM-Guided Search", "..."),
        Section(1, "3. SwarmEvolve Architecture",
                "We formulate the evolutionary optimization loop..."),
        Section(2, "3.1 Problem Formulation",
                "Let P be the candidate pool of programs..."),
        Section(2, "3.2 Latent Agent Swarm Communication",
                "To prevent communication bottlenecks..."),
        Section(1, "4. Experiments and Results",
                "We evaluate on symbolic discovery and code synthesis..."),
        Section(2, "4.1 Benchmark Setup",
                "All runs utilize 8x H100 GPUs..."),
        Section(2, "4.2 Comparative Performance",
                "Table 1 compares SwarmEvolve against baselines..."),
        Section(1, "5. Conclusion",
                "In this work, we demonstrated..."),
    ]

    doc = build_arxiv_json(
        doc_id="arxiv_2611.08483v1",
        title="SwarmEvolve: Latent Agent Swarms for Evolutionary Discovery",
        authors=["Qile Jiang", "George Em Karniadakis"],
        abstract="LLM-guided evolutionary search uses AI agents...",
        primary_category="cs.AI",
        sections=flat,
        references_raw="1. Brown et al. (2020). Language models are few-shot learners...",
    )

    Path("arxiv_2611_08483v1.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(doc, indent=2)[:2000])