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

METADATA_BATCH_SIZE = 15
METADATA_MAX_RETRIES = 3
METADATA_BACKOFF_BASE = 15
METADATA_INTER_BATCH_SLEEP = 3


def _norm(s: str) -> str:
    h = _PUNCT.sub(" ", s.lower())
    return _NORM.sub(" ", h).strip()


def _fuzzy_match(norm_heading: str, norm_line: str) -> bool:
    if not norm_heading or not norm_line:
        return False
    if norm_heading == norm_line:
        return True
    if len(norm_heading) < 5:
        return False
    # Prefix match — heading at start of line (common in pypdf output)
    if norm_line.startswith(norm_heading):
        return True
    if abs(len(norm_line) - len(norm_heading)) > 15:
        return False
    return norm_heading in norm_line or norm_line in norm_heading


# ── metadata: resilient fetch ───────────────────────────────────────────
def fetch_arxiv_metadata_batch(arxiv_ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in range(0, len(arxiv_ids), METADATA_BATCH_SIZE):
        chunk = arxiv_ids[i:i + METADATA_BATCH_SIZE]
        out.update(_fetch_one_metadata_batch(chunk))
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

    outline_sections = _sections_from_outline(reader)
    if outline_sections:
        _attach_content_via_line_scan(outline_sections, full_text)
    outline_quality = _evaluate_extraction_quality(outline_sections, len(full_text))

    text_sections = _sections_from_text(full_text)
    text_quality = _evaluate_extraction_quality(text_sections, len(full_text))

    priority = {"good": 4, "suspicious": 3, "sparse": 2,
                "over_extracted": 2, "pathological": 1, "empty": 0}
    op, tp = priority[outline_quality], priority[text_quality]

    if op > tp:
        return outline_sections, full_text
    if tp > op:
        print(f"  [info] text extraction preferred "
              f"(outline={outline_quality}, text={text_quality})")
        return text_sections, full_text

    # Tie: avoid over-extraction
    if len(text_sections) > 3 * max(len(outline_sections), 10):
        return outline_sections, full_text
    if len(outline_sections) > 3 * max(len(text_sections), 10):
        return text_sections, full_text
    return (text_sections if len(text_sections) >= len(outline_sections)
            else outline_sections), full_text


def _evaluate_extraction_quality(sections: list[Section], total_chars: int) -> str:
    if not sections:
        return "empty"
    sizes = [len(s.content) for s in sections]
    empty_count = sum(1 for s in sizes if s < 30)
    max_ratio = max(sizes) / max(total_chars, 1)

    if empty_count / len(sections) > 0.5:
        return "sparse"
    if max_ratio > 0.6:
        return "pathological"
    if len(sections) > 120:
        return "over_extracted"
    if max_ratio > 0.5:
        return "suspicious"
    return "good"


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


# ── boundary detection (permissive — used for cut points only) ─────────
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


# ── STRICT section detection (used for real heading extraction) ────────
_REF_PATTERN = re.compile(
    r"\bet\s+al\.?\b|https?://|\bdoi:\s*10\.|\barxiv\.org\b",
    re.IGNORECASE,
)
_CITATION_YEAR = re.compile(r"\(\d{4}[a-z]?\)")
_MATH_CHARS    = re.compile(r"[\\${}∑∫∂]")
_NUMBERED_HEAD = re.compile(r"^(\d+(?:\.\d+){0,3})\.?\s+(.+)$")
_ROMAN_HEAD    = re.compile(r"^([IVXLC]+)\.?\s+(.+)$")
_ALL_CAPS_HEAD = re.compile(r"^[A-Z][A-Z0-9\s\-:&]{3,}$")

_KNOWN_HEADING_NAMES = {
    "abstract", "introduction", "related work", "background",
    "methods", "method", "methodology", "approach", "experiments",
    "experiment", "results", "result", "discussion", "conclusion",
    "conclusions", "limitations", "future work", "references",
    "bibliography", "acknowledgments", "acknowledgements",
    "appendix", "appendices", "evaluation", "analysis",
    "preliminaries", "summary", "observations", "findings",
}


def _looks_like_heading(line: str) -> tuple[bool, int]:
    """Strict heading check. Returns (is_heading, level)."""
    s = line.strip()
    if not (3 <= len(s) <= 80):
        return False, 1

    # Reject reference / citation patterns
    if _REF_PATTERN.search(s):
        return False, 1
    if _CITATION_YEAR.search(s):
        return False, 1
    # Reject math
    if _MATH_CHARS.search(s):
        return False, 1
    # Reject multi-comma sentences
    if s.count(",") > 2:
        return False, 1

    words = s.split()
    if len(words) > 12:
        return False, 1

    # Sentence-ending period → reject unless very short
    if s.endswith((".", "?", "!")) and len(words) > 3:
        return False, 1

    # Numbered heading
    m = _NUMBERED_HEAD.match(s)
    if m:
        level = m.group(1).count(".") + 1
        rest = m.group(2).strip()
        words_rest = rest.split()
        if not words_rest:
            return False, 1
        first = words_rest[0]
        if not (first[0].isupper() or rest.isupper()):
            return False, 1
        # >6 words after number → likely sentence, not heading (unless all-caps)
        if len(words_rest) > 6 and not rest.isupper():
            return False, 1
        return True, level

    # Roman-numeral heading
    m = _ROMAN_HEAD.match(s)
    if m and m.group(2).strip()[:1].isupper():
        return True, 1

    # All-caps heading
    if _ALL_CAPS_HEAD.match(s) and len(words) <= 8:
        return True, 1

    # Known IMRaD name — short only
    if len(words) <= 6 and _norm(s) in _KNOWN_HEADING_NAMES:
        return True, 1

    return False, 1


def _sections_from_text(full_text: str) -> list[Section]:
    """Strict text-based heading detection."""
    lines = full_text.split("\n")
    candidates: list[tuple[int, int, str]] = []
    last_heading_line = -1
    MIN_GAP = 3

    for i, line in enumerate(lines):
        is_heading, level = _looks_like_heading(line)
        if not is_heading:
            continue
        if i - last_heading_line < MIN_GAP:
            continue
        next_content = "\n".join(lines[i + 1:i + 8]).strip()
        if len(next_content) < 50:
            continue
        candidates.append((i, level, line.strip()))
        last_heading_line = i

    if not candidates:
        return []

    out: list[Section] = []
    for k, (line_i, level, heading) in enumerate(candidates):
        end = candidates[k + 1][0] if k + 1 < len(candidates) else len(lines)
        content = "\n".join(lines[line_i + 1:end]).strip()
        out.append(Section(level=level, heading=heading, content=content))
    return out


# ── boundary attachment ─────────────────────────────────────────────────
def _attach_content_via_line_scan(sections: list[Section], full_text: str) -> None:
    lines = full_text.split("\n")
    headings = [_norm(strip_numbering(s.heading)) for s in sections]
    line_idx = [-1] * len(sections)
    cursor = 0

    # Exact match
    for i, nh in enumerate(headings):
        for j in range(cursor, len(lines)):
            if _norm(strip_numbering(lines[j])) == nh:
                line_idx[i] = j
                cursor = j + 1
                break
    # Fuzzy match
    for i, nh in enumerate(headings):
        if line_idx[i] >= 0:
            continue
        for j in range(cursor, len(lines)):
            if _fuzzy_match(nh, _norm(strip_numbering(lines[j]))):
                line_idx[i] = j
                cursor = j + 1
                break

    matched = sum(1 for idx in line_idx if idx >= 0)
    if len(sections) > 2 and matched < len(sections) * 0.4:
        print(f"  [info] only {matched}/{len(sections)} outline headings matched "
              f"(<40%) — sparse content, quality comparison will decide")

    expected_avg = len(lines) // max(len(sections), 1)
    abs_cap = max(100, min(expected_avg * 4, int(len(lines) * 0.35)))

    for i, sec in enumerate(sections):
        if line_idx[i] < 0:
            continue
        start = line_idx[i] + 1
        end = len(lines)
        for k in range(i + 1, len(sections)):
            if line_idx[k] > line_idx[i]:
                end = line_idx[k]
                break
        for k in range(start, min(end, len(lines))):
            if _is_text_heading(lines, k):
                end = k
                break
        if end - start > abs_cap:
            end = start + abs_cap
        sec.content = "\n".join(lines[start:end]).strip()


# ── abstract fallback + reference extraction ────────────────────────────
def extract_abstract_from_pdf_text(full_text: str) -> str:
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
    """Stricter reference extraction supporting common heading styles."""
    m = re.search(
        r"(?m)^\s*(?:\d+\.?\s+)?(?:References|Bibliography|REFERENCES|"
        r"Works\s+Cited|Literature\s+Cited)\s*:?\s*$",
        full_text,
    )
    if not m:
        return ""
    start = m.end()
    nxt = re.search(
        r"(?m)^\s*(?:\d+\.?\s+)?(?:Appendix|Supplementary|Acknowledge?ments?|"
        r"Reproducibility|Ethics|Funding)\b",
        full_text[start:], re.IGNORECASE,
    )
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