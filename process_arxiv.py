#!/usr/bin/env python3
"""Step 4 — v0.3 JSON + quality gate.

Usage:
    python process_arxiv.py                     # normal run
    python process_arxiv.py --inspect <id>      # role tree for one paper
    python process_arxiv.py --dump-unknowns     # all `other` headings across all papers
"""
from __future__ import annotations

import csv
import json
import sys
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from arxiv_section_tree import Section, build_arxiv_json
from arxiv_section_roles import SectionRoleMapper, resolve_tree
from config import (
    RAW_DIR, ARXIV_PROCESS_DIR, ARXIV_SUMMARY_JSON, ARXIV_SUMMARY_CSV,
    ARXIV_MIN_TOTAL_CHARS, ARXIV_MIN_ABSTRACT_CHARS,
    ARXIV_MIN_CORE_RATIO, ARXIV_MAX_UNKNOWN_SECTIONS,
)
from arxiv_ingest import (
    fetch_arxiv_metadata_batch, extract_sections_from_pdf,
    extract_references_raw, partition_sections,
    extract_abstract_from_pdf_text,
)


CORE_GROUPS     = {"background", "method", "result", "conclusion"}
REQUIRED_GROUPS = {"background", "method", "result", "conclusion"}


def walk_sections(body: dict[str, Any]) -> Iterator[dict[str, Any]]:
    for node in body.values():
        yield node
        yield from walk_sections(node.get("subsections", {}))


import re   # add at top of file if missing


# Signature patterns for text back-fill (matches heading-style lines only)
_SIGNATURE_PATTERNS = {
    "background": [r"introduction", r"related\s+work", r"background",
                   r"motivation", r"preliminar"],
    "method":     [r"method", r"approach", r"framework", r"architecture",
                   r"model", r"design", r"implementation", r"algorithm"],
    "result":     [r"results?", r"experiments?", r"evaluation", r"findings?",
                   r"analys[ie]s", r"observation", r"benchmark", r"comparison",
                   r"ablation", r"empirical"],
    "conclusion": [r"conclusions?", r"discussion", r"summary", r"limitations?",
                   r"final remarks?", r"closing remarks?", r"takeaways?",
                   r"reflections?", r"future\s+work", r"concluding"],
}


def evaluate_quality(
    doc: dict[str, Any],
    sections_flat: list[Section],
    full_text: str,
) -> dict[str, Any]:
    reasons: list[str] = []

    total_chars = len(full_text)
    if total_chars < ARXIV_MIN_TOTAL_CHARS:
        return _gate("quarantined", ["EXTRACTED_TEXT_TOO_SHORT"],
                     total_chars=total_chars, sections_found=len(sections_flat))
    if not sections_flat:
        return _gate("quarantined", ["NO_SECTIONS_DETECTED"],
                     total_chars=total_chars, sections_found=0)

    fm = doc["front_matter"]
    if not fm.get("title"):
        reasons.append("NO_TITLE")
    if not fm.get("authors"):
        reasons.append("NO_AUTHORS")
    if len(fm["abstract"]["knowledge"]) < ARXIV_MIN_ABSTRACT_CHARS:
        reasons.append("NO_ABSTRACT")

    by_role:  dict[str, int] = {}
    by_group: dict[str, int] = {}
    unknown_heavy = 0
    empty_sections = 0
    core_chars    = 0
    appendix_chars = 0
    other_body_chars = 0   # NEW

    for node in walk_sections(doc["body"]):
        sr    = node.get("section_role") or {}
        role  = sr.get("canonical_role", "other")
        group = sr.get("role_group",     "other")
        by_role[role]   = by_role.get(role, 0) + 1
        by_group[group] = by_group.get(group, 0) + 1
        n_chars = len(node.get("knowledge", ""))
        if n_chars == 0:
            empty_sections += 1
        if group in CORE_GROUPS:
            core_chars += n_chars
        if role == "appendix":
            appendix_chars += n_chars
        if role == "other" and n_chars > 500:
            unknown_heavy += 1
        if role == "other":
            other_body_chars += n_chars

    present_groups = set(by_group) - {"other"}

    if "experiment" in by_role:
        present_groups.add("method")
        present_groups.add("result")
    if "result" in present_groups and "method" not in present_groups:
        if len(by_role) >= 3:
            present_groups.add("method")

    # Back-fill from PDF text
    backfilled_groups: list[str] = []
    for missing_group in REQUIRED_GROUPS - present_groups:
        for pattern in _SIGNATURE_PATTERNS.get(missing_group, []):
            if re.search(rf"^\s*(\d+(?:\.\d+)*\.?\s+)?{pattern}\b",
                         full_text, re.IGNORECASE | re.MULTILINE):
                present_groups.add(missing_group)
                backfilled_groups.append(missing_group)
                break

    missing_groups  = sorted(REQUIRED_GROUPS - present_groups)
    imrad_compliant = not missing_groups
    if not imrad_compliant:
        reasons.extend(f"NO_{g.upper()}_GROUP" for g in missing_groups)

    refs_chars = len(doc["back_matter"].get("References", {}).get("knowledge", ""))

    # ── LOW_CORE fix: use body_chars (total − refs − appendix) as denominator
    body_chars = max(total_chars - refs_chars - appendix_chars, 1)
    core_ratio_of_body = round(core_chars / body_chars, 4)
    core_ratio = round(core_chars / max(total_chars, 1), 4)

    # Flag only if core is small BOTH absolutely (<5000 chars) AND
    # relatively (<25% of body) — a legit paper with short intro but normal
    # method/results would still pass.
    if core_chars < 5000 and core_ratio_of_body < 0.25:
        reasons.append("LOW_CORE_TO_TOTAL_RATIO")

    if unknown_heavy > ARXIV_MAX_UNKNOWN_SECTIONS and not imrad_compliant:
        reasons.append("TOO_MANY_UNKNOWN_SECTIONS")

    if "NO_TITLE" in reasons and not by_role:
        status = "quarantined"
    elif len(missing_groups) >= 2:
        status = "quarantined"
    elif reasons:
        status = "flagged"
    else:
        status = "accepted"

    return _gate(
        status, reasons,
        total_chars=total_chars,
        body_chars=body_chars,
        sections_found=len(sections_flat),
        body_sections=len(list(walk_sections(doc["body"]))),
        sections_by_role=by_role,
        sections_by_group=by_group,
        present_groups=sorted(present_groups),
        backfilled_groups=backfilled_groups,
        imrad_compliant=imrad_compliant,
        missing_groups=missing_groups,
        core_chars=core_chars,
        references_chars=refs_chars,
        appendix_chars=appendix_chars,
        other_body_chars=other_body_chars,
        core_to_total_ratio=core_ratio,
        core_ratio_of_body=core_ratio_of_body,
        unknown_heavy_sections=unknown_heavy,
        empty_sections=empty_sections,
    )

def _gate(status: str, reasons: list[str], **metrics) -> dict[str, Any]:
    return {
        "status": status,
        "validation_reasons": reasons,
        "metrics": metrics,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }


def process_one(entry: dict[str, Any], meta: dict[str, Any],
                mapper: SectionRoleMapper) -> dict[str, Any]:
    arxiv_id = entry.get("native_id", "")
    doc_id = f"arxiv_{arxiv_id}"
    out_dir = ARXIV_PROCESS_DIR / arxiv_id
    out_dir.mkdir(parents=True, exist_ok=True)

    result: dict[str, Any] = {
        "doc_id": doc_id, "arxiv_id": arxiv_id, "title": meta.get("title", ""),
        "status": "quarantined", "reasons": [], "out_dir": str(out_dir),
    }

    if entry.get("error"):
        result["reasons"] = [f"INGEST_FAILED: {entry['error']}"]
        _write_gate(out_dir, _gate("quarantined", result["reasons"]))
        return result

    pdf_path = Path(entry["raw_path"]) if entry.get("raw_path") else None
    if not pdf_path or not pdf_path.exists():
        result["reasons"] = ["PDF_MISSING"]
        _write_gate(out_dir, _gate("quarantined", result["reasons"]))
        return result

    try:
        sections, full_text = extract_sections_from_pdf(pdf_path)
    except Exception as exc:
        result["reasons"] = [f"PDF_PARSE_ERROR: {type(exc).__name__}: {exc}"]
        _write_gate(out_dir, _gate("quarantined", result["reasons"]))
        return result

    body_sections, refs_from_tree = partition_sections(sections, mapper)
    references_raw = refs_from_tree or extract_references_raw(full_text)

    try:
        abstract_final = (meta.get("abstract", "").strip()
                          or extract_abstract_from_pdf_text(full_text))
        title_final = (meta.get("title", "").strip()
                       or entry.get("title", "").strip()
                       or "Untitled")
        doc = build_arxiv_json(
            doc_id=doc_id, title=title_final,
            authors=meta.get("authors", []),
            abstract=abstract_final,
            primary_category=meta.get("primary_category", ""),
            sections=body_sections,
            references_raw=references_raw,
        )
        resolve_tree(doc["body"], mapper)
        gate = evaluate_quality(doc, body_sections, full_text)
        doc["quality_gate"] = gate
    except Exception as exc:
        tb = traceback.format_exc(limit=2)
        result["reasons"] = [f"TREE_BUILD_FAILED: {type(exc).__name__}: {exc}"]
        _write_gate(out_dir, _gate("quarantined", result["reasons"], traceback=tb))
        return result

    (out_dir / "v0.3.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_gate(out_dir, gate)

    result.update({
        "status": gate["status"],
        "reasons": gate["validation_reasons"],
        "n_sections": gate["metrics"].get("body_sections", 0),
        "total_chars": gate["metrics"].get("total_chars", 0),
        "sections_by_group": gate["metrics"].get("sections_by_group", {}),
        "imrad_compliant": gate["metrics"].get("imrad_compliant", False),
    })
    return result


def _write_gate(out_dir: Path, gate: dict[str, Any]) -> None:
    (out_dir / "quality_gate.json").write_text(
        json.dumps(gate, indent=2, ensure_ascii=False), encoding="utf-8")


def _write_summary(results: list[dict[str, Any]]) -> None:
    counts = {"accepted": 0, "flagged": 0, "quarantined": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    summary = {
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "total": len(results),
        "counts": counts,
        "papers": results,
    }
    ARXIV_SUMMARY_JSON.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    with ARXIV_SUMMARY_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["arxiv_id", "doc_id", "status", "reasons",
                            "n_sections", "total_chars", "imrad_compliant"])
        writer.writeheader()
        for r in results:
            writer.writerow({
                "arxiv_id": r["arxiv_id"], "doc_id": r["doc_id"],
                "status": r["status"], "reasons": "; ".join(r["reasons"]),
                "n_sections": r.get("n_sections", 0),
                "total_chars": r.get("total_chars", 0),
                "imrad_compliant": r.get("imrad_compliant", False),
            })


def dump_unknowns() -> int:
    """Print every `other`-role heading across all papers, with counts."""
    unknown: Counter = Counter()
    for paper_dir in ARXIV_PROCESS_DIR.iterdir():
        if not paper_dir.is_dir():
            continue
        path = paper_dir / "v0.3.json"
        if not path.exists():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in walk_sections(doc["body"]):
            sr = node.get("section_role") or {}
            if sr.get("canonical_role") == "other":
                n_chars = len(node.get("knowledge", ""))
                if n_chars >= 500:
                    unknown[node.get("heading", "")] += 1
    if not unknown:
        print("No unknown-role sections with >=500 chars.")
        return 0
    for heading, count in unknown.most_common():
        print(f"{count:>3}  {heading}")
    print(f"\nTotal distinct unknown headings: {len(unknown)}")
    return 0


def inspect(arxiv_id: str) -> int:
    path = ARXIV_PROCESS_DIR / arxiv_id / "v0.3.json"
    if not path.exists():
        print(f"✗ {path} not found — run process_arxiv.py first.")
        return 1
    doc = json.loads(path.read_text(encoding="utf-8"))

    def walk(node: dict[str, Any], depth: int = 0) -> None:
        sr = node.get("section_role") or {}
        pad = "  " * depth
        n_chars = len(node.get("knowledge", ""))
        flag = "  ⚠" if n_chars == 0 else ""
        print(f"{pad}{node.get('heading', '')!r:60}  "
              f"role={sr.get('canonical_role','-'):15} "
              f"group={sr.get('role_group','-'):12} "
              f"by={sr.get('matched_by','-'):10} "
              f"{n_chars:>6}c{flag}")
        for sub in node.get("subsections", {}).values():
            walk(sub, depth + 1)

    print(f"── {arxiv_id}: body tree ──")
    for node in doc["body"].values():
        walk(node)
    print(f"\n── quality_gate ──")
    print(json.dumps(doc.get("quality_gate", {}), indent=2))
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--inspect":
        if len(sys.argv) < 3:
            print("Usage: python process_arxiv.py --inspect <arxiv_id>")
            return 1
        return inspect(sys.argv[2])

    if len(sys.argv) > 1 and sys.argv[1] == "--dump-unknowns":
        return dump_unknowns()

    log_path = RAW_DIR / "access_log.json"
    if not log_path.exists():
        print(f"✗ {log_path} not found — run access_url.py first.")
        return 1

    log = json.loads(log_path.read_text(encoding="utf-8"))
    arxiv_entries = [e for e in log if e.get("source") == "arxiv"]
    if not arxiv_entries:
        print("No arXiv entries in access log.")
        return 0

    print(f"\n=== Processing {len(arxiv_entries)} arXiv paper(s) ===")
    meta = fetch_arxiv_metadata_batch([e["native_id"] for e in arxiv_entries])
    mapper = SectionRoleMapper()

    results: list[dict[str, Any]] = []
    for i, entry in enumerate(arxiv_entries, start=1):
        aid = entry["native_id"]
        m = meta.get(aid, {})
        r = process_one(entry, m, mapper)
        results.append(r)
        mark = {"accepted": "✓ ACCEPTED", "flagged": "⚠ FLAGGED",
                "quarantined": "✗ QUARANTINED"}[r["status"]]
        reason_str = f" ({', '.join(r['reasons'])})" if r["reasons"] else ""
        print(f"  [{i}/{len(arxiv_entries)}] {aid:20} {mark}"
              f"  {r.get('n_sections', 0):>2} sections, "
              f"{r.get('total_chars', 0):>7} chars{reason_str}")

    _write_summary(results)
    counts = {s: sum(1 for r in results if r["status"] == s)
              for s in ("accepted", "flagged", "quarantined")}
    print(f"\nSummary: {counts['accepted']} accepted · "
          f"{counts['flagged']} flagged · {counts['quarantined']} quarantined")
    print(f"Report → {ARXIV_SUMMARY_JSON}")
    return 0 if counts["quarantined"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())