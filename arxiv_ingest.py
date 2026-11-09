#!/usr/bin/env python3
"""Fetch arXiv metadata and extract a section tree from a cached PDF."""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

from config import TIMEOUT, USER_AGENT, ARXIV_SLEEP_SECONDS
from arxiv_section_tree import Section, strip_numbering


ATOM  = {"a": "http://www.w3.org/2005/Atom",
         "arxiv": "http://arxiv.org/schemas/atom"}
_NORM  = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s&-]")

# Metadata fetch retry policy
METADATA_BATCH_SIZE = 15       # arXiv recommends ≤ 20; use 15 for margin
METADATA_MAX_RETRIES = 3
METADATA_BACKOFF_BASE = 15     # seconds; doubles each retry
METADATA_INTER_BATCH_SLEEP = 3


def _norm(s: str) -> str:
    h = _PUNCT.sub(" ", s.lower())
    return _NORM.sub(" ", h).strip()


def _fuzzy_match(norm_heading: str, norm_line: str) -> bool:
    if not norm_heading or not norm_line:
        return False
    if norm_heading == norm_line:
        return True
    if len(norm_heading) < 10:
        return False
    if abs(len(norm_line) - len(norm_heading)) > 15:
        return False
    return norm_heading in norm_line or norm_line in norm_heading


# ── metadata: resilient fetch ───────────────────────────────────────────
def fetch_arxiv_metadata_batch(arxiv_ids: list[str]) -> dict[str, dict]:
    """Fetch metadata with retries on 429 and per-batch isolation."""
    out: dict[str, dict] = {}
    for i in range(0, len(arxiv_ids), METADATA_BATCH_SIZE):
        chunk = arxiv_ids[i:i + METADATA_BATCH_SIZE]
        chunk_data = _fetch_one_metadata_batch(chunk)
        out.update(chunk_data)
        time.sleep(METADATA_INTER_BATCH_SLEEP)
    return out


def _fetch_one_metadata_batch(chunk: list[str]) -> dict[str, dict]:
    params = {"id_list": ",".join(chunk), "max_results": len(chunk)}
    url = "https://export.arxiv.org/api/query"
    for attempt in range(METADATA_MAX_RETRIES):
        try:
            r = requests.get(url, params=params, timeout=TIMEOUT,
                             headers={"User-Agent": USER_AGENT})
            if r.status_code == 429:
                wait = METADATA_BACKOFF_BASE * (2 ** attempt)
                print(f"  [retry] arXiv 429 (attempt {attempt + 1}/"
                      f"{METADATA_MAX_RETRIES}), waiting {wait}s")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return _parse_atom_entries(r.text)
        except requests.HTTPError as exc:
            if attempt == METADATA_MAX_RETRIES - 1:
                print(f"  [error] metadata batch {chunk[0]}..{chunk[-1]}: {exc}")
                break
            time.sleep(METADATA_BACKOFF_BASE * (attempt + 1))
        except Exception as exc:
            print(f"  [error] metadata batch: {type(exc).__name__}: {exc}")
            break
    return {}


def _parse_atom_entries(xml_text: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for entry in root.findall("a:entry", ATOM):
        raw_id = entry.findtext("a:id", default="", namespaces=ATOM)
        arxiv_id = (raw_id.rsplit("/abs/", 1)[-1]
                    if "/abs/" in raw_id else raw_id.rsplit("/", 1)[-1])
        if not arxiv_id:
            continue
        authors = [
            a.findtext("a:name", default="", namespaces=ATOM).strip()
            for a in entry.findall("a:author", ATOM)
        ]
        categories = [c.attrib.get("term", "")
                      for c in entry.findall("a:category", ATOM)]
        prim = entry.find("arxiv:primary_category", ATOM)
        out[arxiv_id] = {
            "title": " ".join(
                entry.findtext("a:title", default="", namespaces=ATOM).split()),
            "abstract": " ".join(
                entry.findtext("a:summary", default="", namespaces=ATOM).split()),
            "authors": [a for a in authors if a],
            "primary_category":
                prim.attrib.get("term", "") if prim is not None else "",
            "all_categories": categories,
            "published": entry.findtext("a:published", default="", namespaces=ATOM),
        }
    return out


# ── PDF text + sections ─────────────────────────────────────────────────
def extract_full_text(pdf_path: Path) -> str:
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "")
                     for p in PdfReader(str(pdf_path)).pages).strip()


def extract_sections_from_pdf(pdf_path: Path) -> tuple[list[Section], str]:
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join((p.extract_text() or "") for p in reader.pages).strip()

    sections = _sections_from_outline(reader)
    if sections:
        _attach_content_via_line_scan(sections, full_text)
        # If Layer 0 discarded content, fall back to text-based extraction
        if not any(s.content for s in sections):
            print(f"  [warn] discarding {len(sections)} outline sections, "
                  f"trying text extraction")
            sections = []

    if not sections:
        sections = _sections_from_text(full_text)
    return sections, full_text


def _sections_from_outline(reader) -> list[Section]:
    try:
        outline = reader.outline
    except Exception:
        return []
    if not outline:
        return []
    flat: list[Section] = []

    def walk(items, level: int) -> None:
        for item in items:
            if isinstance(item, list):
                walk(item, level + 1)
                continue
            try:
                title = item.title
            except AttributeError:
                continue
            if isinstance(title, bytes):
                title = title.decode("utf-8", "replace")
            title = title.strip()
            if title and len(title) < 200:
                flat.append(Section(level=level, heading=title, content=""))

    walk(outline, 1)
    return flat


# ── text-based heading detection (used by boundary cap) ─────────────────
_TEXT_HEAD_NUM = re.compile(r"^(\d+(?:\.\d+){0,3})\.?\s+[A-Z][A-Za-z]")
_TEXT_HEAD_NAMES = {
    "introduction", "related work", "background", "methods", "method",
    "approach", "experiments", "experiment", "results", "result",
    "discussion", "conclusion", "conclusions", "limitations", "future work",
    "references", "bibliography", "acknowledgments", "acknowledgements",
    "appendix", "appendices", "abstract", "evaluation", "analysis",
    "preliminaries", "summary", "observations", "findings",
}


def _is_text_heading(lines: list[str], k: int) -> bool:
    """Conservative heading detector — 2 rules, both high-precision."""
    if k < 0 or k >= len(lines):
        return False
    s = lines[k].strip()
    if not (3 <= len(s) <= 100):
        return False
    n = _norm(s)
    if n in _TEXT_HEAD_NAMES:
        return True
    if _TEXT_HEAD_NUM.match(s):
        return True
    return False


# ── boundary attachment (3-layer cap) ───────────────────────────────────
def _attach_content_via_line_scan(sections: list[Section], full_text: str) -> None:
    """Fill each section's content with 3 boundary layers.

    Layer 0: match-rate check — if <40% of headings matched, discard outline.
    Layer 1: next FOUND outline heading
    Layer 2: next text-detected heading
    Layer 3: hard cap at min(4× expected avg, 35% of total lines)
    """
    lines = full_text.split("\n")
    headings = [_norm(strip_numbering(s.heading)) for s in sections]
    line_idx = [-1] * len(sections)
    cursor = 0

    # Exact match pass
    for i, nh in enumerate(headings):
        for j in range(cursor, len(lines)):
            if _norm(strip_numbering(lines[j])) == nh:
                line_idx[i] = j
                cursor = j + 1
                break

    # Fuzzy fallback pass
    for i, nh in enumerate(headings):
        if line_idx[i] >= 0:
            continue
        for j in range(cursor, len(lines)):
            if _fuzzy_match(nh, _norm(strip_numbering(lines[j]))):
                line_idx[i] = j
                cursor = j + 1
                break

    # LAYER 0: if most headings didn't match, the outline is unreliable.
    # Return early with empty content — caller will discard these sections
    # and use _sections_from_text instead.
    matched = sum(1 for idx in line_idx if idx >= 0)
    if len(sections) > 2 and matched < len(sections) * 0.4:
        print(f"  [warn] only {matched}/{len(sections)} outline headings matched "
              f"(<40%) — outline unreliable, using text extraction")
        for s in sections:
            s.content = ""
        return

    # Compute cap
    expected_avg = len(lines) // max(len(sections), 1)
    abs_cap = max(100, min(expected_avg * 4, int(len(lines) * 0.35)))

    for i, sec in enumerate(sections):
        if line_idx[i] < 0:
            continue
        start = line_idx[i] + 1
        end = len(lines)

        # Layer 1: outline next-found
        for k in range(i + 1, len(sections)):
            if line_idx[k] > line_idx[i]:
                end = line_idx[k]
                break

        # Layer 2: text-detected heading cap
        for k in range(start, min(end, len(lines))):
            if _is_text_heading(lines, k):
                end = k
                break

        # Layer 3: hard cap
        if end - start > abs_cap:
            end = start + abs_cap

        sec.content = "\n".join(lines[start:end]).strip()

    total = len(full_text)
    for sec in sections:
        if total and len(sec.content) > total * 0.5:
            print(f"  [warn] section {sec.heading!r} = "
                  f"{len(sec.content)}/{total} chars (>50%) — capped at {abs_cap} lines")

def _sections_from_text(full_text: str) -> list[Section]:
    lines = full_text.split("\n")
    _KNOWN_ALIASES = {
        "abstract", "introduction", "related work", "background",
        "methods", "methodology", "approach", "experiments", "results",
        "discussion", "conclusion", "conclusions", "limitations",
        "future work", "references", "bibliography", "acknowledgments",
        "acknowledgements", "appendix", "appendices",
    }
    _NUM = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+([A-Z][A-Za-z][^\n]{1,120})$")
    _ACC = re.compile(r"^(\d+(?:\.\d+)*)\.?\s*[A-Z][A-Z ,\-]{2,80}$")
    candidates: list[tuple[int, int, str]] = []
    for i, line in enumerate(lines):
        s = line.strip()
        if not (3 <= len(s) <= 120):
            continue
        m = _NUM.match(s) or _ACC.match(s)
        if m:
            level = m.group(1).count(".") + 1
            after = "\n".join(lines[i + 1:i + 8]).strip()
            if len(after) >= 80:
                candidates.append((i, level, s))
            continue
        if _norm(s) in _KNOWN_ALIASES:
            after = "\n".join(lines[i + 1:i + 8]).strip()
            if len(after) >= 80:
                candidates.append((i, 1, s))
    if not candidates:
        return []
    out: list[Section] = []
    for k, (line_i, level, heading) in enumerate(candidates):
        end = candidates[k + 1][0] if k + 1 < len(candidates) else len(lines)
        out.append(Section(level=level, heading=heading,
                           content="\n".join(lines[line_i + 1:end]).strip()))
    return out


# ── abstract fallback from PDF ──────────────────────────────────────────
def extract_abstract_from_pdf_text(full_text: str) -> str:
    """Fallback when metadata API fails: read Abstract from PDF front matter."""
    lines = full_text.split("\n")
    for i, line in enumerate(lines[:200]):
        if _norm(line) == "abstract":
            chunks: list[str] = []
            total = 0
            for j in range(i + 1, min(i + 60, len(lines))):
                ln = lines[j].strip()
                if not ln:
                    continue
                if _is_text_heading(lines, j):
                    break
                chunks.append(ln)
                total += len(ln)
                if total > 3000:
                    break
            return " ".join(chunks).strip()
    return ""


def extract_references_raw(full_text: str) -> str:
    m = re.search(r"\n(References|Bibliography|REFERENCES)\s*\n", full_text)
    if not m:
        return ""
    start = m.end()
    nxt = re.search(r"\n(Appendix|Supplementary|Acknowledge?ments?)\b",
                    full_text[start:], re.IGNORECASE)
    end = start + nxt.start() if nxt else len(full_text)
    return full_text[start:end].strip()


def partition_sections(sections: list[Section], mapper) -> tuple[list[Section], str]:
    body: list[Section] = []
    ref_chunks: list[str] = []
    for s in sections:
        role = mapper.classify(s.heading)["canonical_role"]
        if role == "references":
            ref_chunks.append(s.content)
        else:
            body.append(s)
    return body, "\n\n".join(ref_chunks).strip()