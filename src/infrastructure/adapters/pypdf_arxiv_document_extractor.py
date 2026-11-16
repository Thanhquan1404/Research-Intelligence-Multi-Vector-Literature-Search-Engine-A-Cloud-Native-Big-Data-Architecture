"""pypdf extraction adapter implementing ``PdfExtractorPort`` (``v1.7`` heuristics)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.services.arxiv_section_tree_builder import is_text_heading, strip_numbering
from src.shared.outline_heading_fuzzy_matcher import fuzzy_match
from src.shared.paper_text_normalizer import norm_text
from src.shared.utf8_cp1251_encoding_repairer import repair_encoding

_KNOWN_HEADING_NAMES = {
    "abstract", "introduction", "related work", "background",
    "methods", "method", "methodology", "approach", "experiments",
    "experiment", "results", "result", "discussion", "conclusion",
    "conclusions", "limitations", "future work", "references",
    "bibliography", "acknowledgments", "acknowledgements",
    "appendix", "appendices", "evaluation", "analysis",
    "preliminaries", "summary", "observations", "findings",
}

_AFFILIATION_PREFIXES = (
    "department", "university", "school of", "faculty", "college",
    "laboratory", "institute", "center for", "centre for",
)

_TABLE_ROW_HEAD = re.compile(r"^\d+\s+[A-Z][A-Za-z0-9]*\s*[\(,]")
_REF_PATTERN = re.compile(
    r"\bet\s+al\.?\b|https?://|\bdoi:\s*10\.|\barxiv\.org\b",
    re.IGNORECASE,
)
_CITATION_YEAR = re.compile(r"\(\d{4}[a-z]?\)")
_MATH_CHARS = re.compile(r"[\\${}∑∫∂]")
_NUMBERED_HEAD = re.compile(r"^(\d+(?:\.\d+){0,3})\.?\s+(.+)$")
_ROMAN_HEAD = re.compile(r"^([IVXLC]+)\.?\s+(.+)$")
_ALL_CAPS_HEAD = re.compile(r"^[A-Z][A-Z0-9\s\-:&]{3,}$")

_TRUNCATED_WORDS = {
    "and", "with", "for", "of", "to", "on", "in", "using", "via", "from",
    "by", "or", "the", "a", "an", "toward", "towards", "against", "within",
    "between", "under", "over", "as", "at", "when", "where", "which", "that",
    "this", "these", "those", "we", "our", "through", "across",
}
_TRUNCATED_SUFFIXES = (
    "-based", "-level", "-driven", "-aware", "-specific", "-focused",
    "-oriented", "-dependent", "-related", "-independent", "-free",
    "-centric", "-agnostic",
)


class PypdfExtractor:
    """Extract repaired text and structured sections from PDF binaries via ``pypdf``."""

    def extract_full_text(self, pdf_path: Path) -> str:
        """Extract all page text from ``pdf_path`` and apply mojibake repair."""
        reader = PdfReader(str(pdf_path))
        raw = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        return repair_encoding(raw)

    def extract_sections(
        self,
        pdf_path: Path,
        full_text: str | None = None,
    ) -> tuple[list[Section], str]:
        """Extract top-level/nested sections via dual outline + text-scan arbitration."""
        reader = PdfReader(str(pdf_path))
        if full_text is None:
            raw = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
            resolved_text = repair_encoding(raw)
        else:
            resolved_text = full_text

        outline_sections = _sections_from_outline(reader)
        if outline_sections:
            _attach_content_via_line_scan(outline_sections, resolved_text)
        outline_quality = _evaluate_extraction_quality(outline_sections, len(resolved_text))

        text_sections = _sections_from_text(resolved_text)
        text_quality = _evaluate_extraction_quality(text_sections, len(resolved_text))

        priority = {
            "good": 4,
            "suspicious": 3,
            "sparse": 2,
            "over_extracted": 2,
            "pathological": 1,
            "empty": 0,
        }
        op, tp = priority[outline_quality], priority[text_quality]

        if op > tp:
            chosen = outline_sections
        elif tp > op:
            print(
                f"  [info] text extraction preferred "
                f"(outline={outline_quality}, text={text_quality})"
            )
            chosen = text_sections
        else:
            if len(text_sections) > 3 * max(len(outline_sections), 10):
                chosen = outline_sections
            elif len(outline_sections) > 3 * max(len(text_sections), 10):
                chosen = text_sections
            else:
                chosen = (
                    text_sections
                    if len(text_sections) >= len(outline_sections)
                    else outline_sections
                )

        chosen = _complete_truncated_headings(chosen, resolved_text)
        chosen = _filter_garbage_sections(chosen, resolved_text)
        return chosen, resolved_text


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


def _is_sentence_heading(heading: str) -> bool:
    if "). " in heading or ".\n" in heading:
        return True
    if ". " in heading and len(heading) > 25:
        return True
    if re.search(r"[a-z]{2,}-$", heading) and " " not in heading:
        return True
    if heading and heading[0].islower():
        return True
    return False


def _is_affiliation_heading(heading: str) -> bool:
    hl = heading.lower().strip()
    if hl.startswith(_AFFILIATION_PREFIXES):
        return True
    if "@" in heading or "://" in heading:
        return True
    return False


def _is_collapsed_word_heading(heading: str) -> bool:
    if " " in heading or len(heading) < 8:
        return False
    uppercase = sum(1 for c in heading if c.isupper())
    return uppercase / len(heading) > 0.6


def _is_table_row_heading(heading: str) -> bool:
    if not heading:
        return False
    if _TABLE_ROW_HEAD.match(heading):
        return True
    if heading[0].isdigit() and any(c in heading for c in "(),[]"):
        return True
    return False


def _filter_garbage_sections(sections: list[Section], full_text: str) -> list[Section]:
    out: list[Section] = []
    full_lower = full_text.lower()

    for s in sections:
        heading = s.heading.strip()
        if not heading:
            continue
        heading_norm = norm_text(strip_numbering(heading))
        content = (s.content or "").strip()
        content_head = content[:30].lower()

        if heading_norm in _KNOWN_HEADING_NAMES:
            out.append(s)
            continue

        if content_head.startswith(("figure ", "fig. ", "fig ", "table ", "tab. ", "tab ")):
            continue
        if _is_table_row_heading(heading):
            continue
        if _is_sentence_heading(heading):
            continue
        if _is_affiliation_heading(heading):
            continue
        if _is_collapsed_word_heading(heading):
            continue

        if len(content) < 50 and not s.subsections:
            continue

        words = heading.split()
        if len(words) <= 2:
            if heading.isupper() and len(content) < 500:
                continue
            if len(content) < 250 and not s.subsections:
                continue

        if full_lower.count(heading.lower()) > 8 and len(content) < 300:
            continue

        out.append(s)

    return out


def _looks_truncated(heading: str) -> bool:
    h = heading.rstrip()
    if not h:
        return False
    if h.endswith("-"):
        return True
    h_lower = h.lower()
    last_word = h_lower.split()[-1] if h_lower.split() else ""
    if last_word in _TRUNCATED_WORDS:
        return True
    return any(h_lower.endswith(suf) for suf in _TRUNCATED_SUFFIXES)


def _complete_truncated_headings(sections: list[Section], full_text: str) -> list[Section]:
    for s in sections:
        _complete_one_heading(s, full_text)
    return sections


def _complete_one_heading(s: Section, full_text: str) -> None:
    h = s.heading.strip()
    if not h or not _looks_truncated(h):
        return
    idx = full_text.find(h)
    if idx < 0:
        return

    tail = full_text[idx + len(h) : idx + len(h) + 200]
    next_line = ""
    for line in tail.split("\n"):
        stripped = line.strip()
        if stripped:
            next_line = stripped
            break
    if not next_line:
        return
    tokens = next_line.split()
    if not tokens:
        return
    first_word = tokens[0]

    if h.endswith("-"):
        cleaned = re.sub(r"[^A-Za-z0-9-]", "", first_word)
        if cleaned:
            s.heading = h[:-1] + cleaned
        return

    if (
        first_word.isalpha()
        and first_word[0].islower()
        and len(first_word) < 20
        and first_word not in _TRUNCATED_WORDS
    ):
        s.heading = h + " " + first_word


def _sections_from_outline(reader: Any) -> list[Section]:
    try:
        outline = reader.outline
    except Exception:
        return []
    if not outline:
        return []
    flat: list[Section] = []

    def walk(items: list[Any], level: int) -> None:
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
            if not title or len(title) > 200:
                continue
            if (
                _is_sentence_heading(title)
                or _is_affiliation_heading(title)
                or _is_table_row_heading(title)
            ):
                continue
            flat.append(Section(level=level, heading=title, content=""))

    walk(outline, 1)
    return flat


def _looks_like_heading(line: str) -> tuple[bool, int]:
    s = line.strip()
    if not (3 <= len(s) <= 80):
        return False, 1
    sl = s.lower()
    if sl.startswith(("figure ", "fig. ", "fig ", "table ", "tab. ", "tab ")):
        return False, 1
    if _REF_PATTERN.search(s):
        return False, 1
    if _CITATION_YEAR.search(s):
        return False, 1
    if _MATH_CHARS.search(s):
        return False, 1
    if s.count(",") > 2:
        return False, 1
    words = s.split()
    if len(words) > 12:
        return False, 1
    if s.endswith((".", "?", "!")) and len(words) > 3:
        return False, 1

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
        if len(words_rest) > 6 and not rest.isupper():
            return False, 1
        return True, level

    m = _ROMAN_HEAD.match(s)
    if m and m.group(2).strip()[:1].isupper():
        return True, 1

    if _ALL_CAPS_HEAD.match(s) and len(words) <= 8:
        if len(words) >= 2:
            return True, 1
        if norm_text(s) in _KNOWN_HEADING_NAMES:
            return True, 1
        return False, 1

    if len(words) <= 6 and norm_text(s) in _KNOWN_HEADING_NAMES:
        return True, 1
    return False, 1


def _complete_heading(heading: str, next_line: str) -> str:
    h = heading.rstrip()
    nl = next_line.strip()
    if not nl:
        return h
    if not re.match(r"^\d+(?:\.\d+)*\.?\s+", h):
        return h
    if h.endswith("-"):
        first = nl.split()[0] if nl.split() else ""
        return h[:-1] + first
    last_word = h.split()[-1].lower() if h.split() else ""
    looks_truncated = last_word in _TRUNCATED_WORDS or any(
        last_word.endswith(suf) for suf in _TRUNCATED_SUFFIXES
    )
    if not looks_truncated:
        return h
    nl_words = nl.split()
    if (
        len(nl_words) <= 3
        and nl_words
        and nl_words[0][0].islower()
        and nl_words[0].isalpha()
    ):
        return h + " " + nl
    return h


def _sections_from_text(full_text: str) -> list[Section]:
    lines = full_text.split("\n")
    candidates: list[tuple[int, int, str, int]] = []
    last_heading_line = -1
    min_gap = 3
    i = 0
    while i < len(lines):
        line = lines[i]
        is_heading, level = _looks_like_heading(line)
        if not is_heading or i - last_heading_line < min_gap:
            i += 1
            continue
        end_idx = i + 1
        heading_text = line.strip()
        if end_idx < len(lines):
            completed = _complete_heading(line, lines[end_idx])
            if completed != line.strip():
                heading_text = completed
                end_idx += 1
        next_content = "\n".join(lines[end_idx : end_idx + 8]).strip()
        if len(next_content) < 50:
            i += 1
            continue
        candidates.append((i, level, heading_text, end_idx))
        last_heading_line = i
        i = end_idx

    if not candidates:
        return []

    out: list[Section] = []
    for k, (_line_i, level, heading, end_idx) in enumerate(candidates):
        content_end = candidates[k + 1][0] if k + 1 < len(candidates) else len(lines)
        out.append(
            Section(
                level=level,
                heading=heading,
                content="\n".join(lines[end_idx:content_end]).strip(),
            )
        )
    return out


def _attach_content_via_line_scan(sections: list[Section], full_text: str) -> None:
    lines = full_text.split("\n")
    headings = [norm_text(strip_numbering(s.heading)) for s in sections]
    line_idx = [-1] * len(sections)
    cursor = 0

    for i, nh in enumerate(headings):
        for j in range(cursor, len(lines)):
            if norm_text(strip_numbering(lines[j])) == nh:
                line_idx[i] = j
                cursor = j + 1
                break

    for i, nh in enumerate(headings):
        if line_idx[i] >= 0:
            continue
        for j in range(cursor, len(lines)):
            if fuzzy_match(nh, norm_text(strip_numbering(lines[j]))):
                line_idx[i] = j
                cursor = j + 1
                break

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
            if is_text_heading(lines, k):
                end = k
                break
        if end - start > abs_cap:
            end = start + abs_cap
        sec.content = "\n".join(lines[start:end]).strip()
