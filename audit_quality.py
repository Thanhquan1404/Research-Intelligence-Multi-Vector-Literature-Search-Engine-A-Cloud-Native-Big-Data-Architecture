#!/usr/bin/env python3
"""Audit v0.3.x output. v5 — stale-aware, appendix-aware.

Usage:
    python audit_quality.py
    python audit_quality.py --sample
    python audit_quality.py --paper <id>
    python audit_quality.py --include-stale   # audit stale too (default: skip)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ARXIV_PROCESS_DIR = Path("data/arxiv_processing")
CURRENT_SCHEMA_PREFIX = "0.3.2"

KNOWN_HEADINGS = {
    "abstract", "introduction", "related work", "related works", "background",
    "preliminaries", "methods", "method", "methodology", "approach",
    "experiments", "experiment", "results", "result", "findings",
    "discussion", "conclusion", "conclusions", "concluding remarks",
    "limitations", "future work", "references", "bibliography",
    "acknowledgments", "acknowledgements", "acknowledgment",
    "appendix", "appendices", "evaluation", "analysis", "summary",
    "observations", "datasets", "dataset", "additional experiments",
    "additional results", "supplementary material", "reproducibility",
    "broader impact", "societal impact", "ethical considerations",
    "experimental setup", "experimental design", "implementation",
    "implementation details", "experimental results", "main results",
    "prior work", "problem formulation", "data availability",
    "code availability", "author contributions", "conflict of interest",
    "funding", "discussion and conclusion", "conclusions and future work",
    "summary and future work", "future directions", "future research",
}

_APPENDIX_LETTER = re.compile(r"^[A-Z]\.\s+\w")
_APPENDIX_ROMAN  = re.compile(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+\w")
_AFFILIATION_RE  = re.compile(
    r"^(department|university|school|faculty|college|institute|laboratory|"
    r"center|centre)\s", re.IGNORECASE)


def walk(body):
    for n in body.values():
        yield n
        yield from walk(n.get("subsections", {}))


def norm(h: str) -> str:
    return " ".join(h.lower().strip().rstrip(".:-—– ").split())


def is_garbage_heading(heading: str, content: str) -> bool:
    """True only for unambiguously-not-heading cases."""
    if not heading:
        return True
    h = heading.strip()

    # Appendix prefixes ARE legitimate
    if _APPENDIX_LETTER.match(h): return False
    if _APPENDIX_ROMAN.match(h):  return False

    # Affiliations ARE legitimate in appendix context but should be filtered
    # as top-level body sections — still report them (they're structurally wrong)
    if _AFFILIATION_RE.match(h): return True

    # Table row: starts with digit, has parens/brackets AND commas
    if h[:1].isdigit() and ("(" in h or ")" in h or "[" in h) and "," in h:
        return True

    # ALL-CAPS single word 3-8 chars, not known IMRaD
    words = h.split()
    if len(words) == 1 and h.isupper() and 3 <= len(h) <= 8:
        if norm(h) not in KNOWN_HEADINGS:
            return True

    # Collapsed word: no space, >10 chars, mostly uppercase
    if len(words) == 1 and len(h) > 10 and \
            sum(c.isupper() for c in h) > len(h) * 0.6:
        return True

    # Mid-sentence: ". " followed by lowercase (NOT "C. Foo")
    if re.search(r"\.\s+[a-z]", h) and len(h) > 20:
        return True

    # Figure/table caption as content
    if content[:10].lower().startswith(("figure ", "table ")):
        return True

    return False


def main() -> int:
    sample_mode = "--sample" in sys.argv
    include_stale = "--include-stale" in sys.argv
    paper_mode = None
    if "--paper" in sys.argv:
        i = sys.argv.index("--paper")
        if i + 1 < len(sys.argv):
            paper_mode = sys.argv[i + 1]

    if paper_mode:
        p = ARXIV_PROCESS_DIR / paper_mode / "v0.3.json"
        if not p.exists():
            print(f"✗ {p} not found"); return 1
        doc = json.loads(p.read_text(encoding="utf-8"))
        print(f"── {paper_mode} ──")
        print(f"schema_version: {doc.get('schema_version')}")
        print(f"fm abstract: {len(doc['front_matter']['abstract'].get('knowledge',''))}c")
        print(f"\nbody headings:")
        for k, n in doc["body"].items():
            sr = n.get("section_role") or {}
            content = n.get("knowledge", "")
            garbage = "🗑" if (sr.get("canonical_role") == "other"
                               and is_garbage_heading(n.get("heading", ""), content)) else " "
            print(f"  {garbage} {k!r:50} role={sr.get('canonical_role','-'):15} "
                  f"{len(content):>6}c")
        return 0

    if not ARXIV_PROCESS_DIR.exists():
        print(f"✗ {ARXIV_PROCESS_DIR} not found"); return 1

    fresh_docs: list[tuple[str, dict]] = []
    stale_docs: list[tuple[str, str]] = []
    for paper_dir in sorted(ARXIV_PROCESS_DIR.iterdir()):
        if not paper_dir.is_dir(): continue
        path = paper_dir / "v0.3.json"
        if not path.exists(): continue
        aid = paper_dir.name
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            stale_docs.append((aid, "invalid-json"))
            continue
        schema = doc.get("schema_version", "missing")
        if schema.startswith(CURRENT_SCHEMA_PREFIX):
            fresh_docs.append((aid, doc))
        else:
            stale_docs.append((aid, schema))

    issues: Counter = Counter()
    paper_issues: dict[str, list[str]] = {}
    garbage_examples: list[tuple[str, str, int]] = []
    real_other_examples: list[tuple[str, str, int]] = []
    total_fresh = len(fresh_docs)

    for aid, doc in fresh_docs:
        this: list[str] = []
        fm_abs = len(doc["front_matter"]["abstract"].get("knowledge", ""))

        # 1. DUPLICATE_ABSTRACT
        body_headings_norm = [norm(n["heading"]) for n in doc["body"].values()]
        if fm_abs >= 100 and any(h == "abstract" or h.startswith("abstract ")
                                 for h in body_headings_norm):
            issues["DUPLICATE_ABSTRACT"] += 1
            this.append(f"DUPLICATE_ABSTRACT(fm={fm_abs}c)")

        # 2. ENCODING
        full = json.dumps(doc, ensure_ascii=False)
        if any(s in full for s in ("вЂ", "в€", "ПЃ")):
            issues["ENCODING_CORRUPTION"] += 1
            this.append("ENCODING_CORRUPTION")

        # 3. GARBAGE_HEADING — trust pipeline classification
        garbage_count = 0
        for n in doc["body"].values():
            sr = n.get("section_role") or {}
            if sr.get("canonical_role", "other") != "other":
                continue  # pipeline classified it → trust it
            h = n.get("heading", "")
            c = n.get("knowledge", "")
            if is_garbage_heading(h, c):
                garbage_count += 1
                if len(garbage_examples) < 20:
                    garbage_examples.append((aid, h, len(c)))
        if garbage_count > 0:
            issues["GARBAGE_HEADING_TOP_LEVEL"] += 1
            this.append(f"GARBAGE_HEADING_TOP_LEVEL({garbage_count})")

        # 4. TRUNCATED_HEADING
        for n in doc["body"].values():
            h = n["heading"].rstrip()
            if h.endswith(("-", " and", " with", " based", " for", " of")):
                issues["TRUNCATED_HEADING"] += 1
                this.append(f"TRUNCATED_HEADING({h[-30:]!r})")
                break

        # 5. HIGH_OTHER_WITH_GARBAGE — only when other-role has garbage
        all_nodes = list(walk(doc["body"]))
        other_nodes = [n for n in all_nodes
                       if (n.get("section_role") or {}).get("canonical_role") == "other"]
        if len(other_nodes) > 3:
            total_c = sum(len(n.get("knowledge", "")) for n in all_nodes)
            other_c = sum(len(n.get("knowledge", "")) for n in other_nodes)
            other_ratio = other_c / max(total_c, 1)
            garbage_in_other = sum(1 for n in other_nodes
                                   if is_garbage_heading(n.get("heading", ""),
                                                         n.get("knowledge", "")))
            if other_ratio > 0.5 and garbage_in_other > 2:
                issues["HIGH_OTHER_WITH_GARBAGE"] += 1
                this.append(f"HIGH_OTHER_WITH_GARBAGE("
                            f"{garbage_in_other}g/{len(other_nodes)}n, "
                            f"{other_ratio:.0%})")
            # collect real content in "other" (dictionary gap signal)
            for n in other_nodes:
                h = n.get("heading", "")
                c = len(n.get("knowledge", ""))
                if not is_garbage_heading(h, n.get("knowledge", "")) and c > 5000:
                    real_other_examples.append((aid, h, c))

        if this:
            paper_issues[aid] = this

    # ── REPORT ──────────────────────────────────────────────────
    print(f"\n=== Quality Audit v5 ===")
    print(f"  Fresh papers (schema {CURRENT_SCHEMA_PREFIX}): {total_fresh}")
    print(f"  Stale papers (older schema):    {len(stale_docs)}")
    if stale_docs:
        print(f"\n  ⚠ {len(stale_docs)} stale paper(s) — audit measures OLD pipeline")
        print(f"  ➜ run: python process_arxiv.py --reprocess-all")
        for aid, schema in stale_docs[:5]:
            print(f"     {aid:22}  (schema: {schema})")
        if len(stale_docs) > 5:
            print(f"     ... and {len(stale_docs) - 5} more")

    if total_fresh == 0:
        print("\n  No fresh papers to audit.")
        return 0

    print(f"\n=== Fresh paper issues ===")
    if not issues:
        print("  ✅ Clean — 0 issues in fresh papers.")
    else:
        for issue, count in issues.most_common():
            pct = 100 * count / total_fresh
            marker = "🔴" if pct > 20 else "🟡" if pct > 10 else "🟢"
            print(f"  {marker} {issue:35} {count:3}/{total_fresh} ({pct:.1f}%)")

    if paper_issues:
        print(f"\n=== Fresh papers with issues ({len(paper_issues)}) ===")
        for aid, iss in sorted(paper_issues.items()):
            print(f"  {aid:22} {', '.join(iss)}")

    if garbage_examples:
        print(f"\n=== Garbage headings in fresh papers ({len(garbage_examples)}) ===")
        for aid, h, c in garbage_examples:
            print(f"  {aid:22} {c:>6}c  {h!r}")

    if sample_mode and real_other_examples:
        print(f"\n=== 'Other' with real content (>5K chars — dictionary gap) ===")
        seen = set()
        for aid, h, c in sorted(real_other_examples, key=lambda x: -x[2]):
            k = norm(h)
            if k in seen: continue
            seen.add(k)
            if len(seen) <= 10:
                print(f"  {aid:22} {c:>6}c  {h!r}")

    # Exit code: 0 if <10% papers have issues
    error_pct = 100 * len(paper_issues) / max(total_fresh, 1)
    print(f"\nFresh-paper error rate: {error_pct:.1f}% "
          f"({'✓ under 10% target' if error_pct < 10 else '⚠ above 10%'})")
    return 0 if error_pct < 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())