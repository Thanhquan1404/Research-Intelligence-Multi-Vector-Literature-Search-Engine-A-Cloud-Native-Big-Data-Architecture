#!/usr/bin/env python3
"""Verify pipeline installation state. Run BEFORE process_arxiv.py."""
import importlib
import inspect
import subprocess
import sys
from pathlib import Path

VERSION_MARKERS = {
    "arxiv_section_tree.py": "0.3.2-arxiv",
    "arxiv_section_roles.py": "1.6.0-arxiv",
    "arxiv_ingest.py":         "v1.7 changes",
    "process_arxiv.py":        "v1.8",       # ← what we're about to install
    "audit_quality.py":        "v4",
}


def check_pycache():
    caches = list(Path(".").glob("__pycache__"))
    if caches:
        print(f"⚠  Found {len(caches)} __pycache__ dir(s) — will use cached bytecode if files unchanged")
        for c in caches:
            print(f"     {c}/")
    else:
        print("✓  No __pycache__ — clean")


def check_file_markers():
    print("\n── Version markers in files ──")
    for filename, marker in VERSION_MARKERS.items():
        path = Path(filename)
        if not path.exists():
            print(f"✗  {filename}: MISSING")
            continue
        content = path.read_text()
        found = marker in content
        status = "✓" if found else "✗"
        print(f"{status}  {filename}: {'contains' if found else 'MISSING'} '{marker}'")


def check_imports():
    print("\n── Imported module versions ──")
    try:
        import arxiv_section_tree
        importlib.reload(arxiv_section_tree)
        src = inspect.getsource(arxiv_section_tree)
        has = "0.3.2-arxiv" in src
        print(f"{'✓' if has else '✗'}  arxiv_section_tree in memory has v0.3.2")
    except Exception as e:
        print(f"✗  arxiv_section_tree: {e}")

    try:
        import arxiv_section_roles
        importlib.reload(arxiv_section_roles)
        src = inspect.getsource(arxiv_section_roles)
        has = "1.6.0-arxiv" in src
        print(f"{'✓' if has else '✗'}  arxiv_section_roles in memory has v1.6")
    except Exception as e:
        print(f"✗  arxiv_section_roles: {e}")

    try:
        import arxiv_ingest
        importlib.reload(arxiv_ingest)
        src = inspect.getsource(arxiv_ingest)
        has = "v1.7 changes" in src
        print(f"{'✓' if has else '✗'}  arxiv_ingest in memory has v1.7")
    except Exception as e:
        print(f"✗  arxiv_ingest: {e}")


def check_one_paper():
    print("\n── One-paper smoke test (2611.09730v1) ──")
    p = Path("data/arxiv_processing/2611.09730v1/v0.3.json")
    if not p.exists():
        print("  (paper not processed yet)")
        return
    import json
    doc = json.loads(p.read_text())
    body_headings = [n["heading"].lower() for n in doc["body"].values()]
    fm_abs = len(doc["front_matter"]["abstract"].get("knowledge", ""))
    print(f"  front_matter abstract: {fm_abs}c")
    print(f"  body has 'abstract': {'YES ⚠ (FIX 1 not applied)' if any('abstract' in h for h in body_headings) else 'no ✓'}")
    print(f"  schema_version: {doc.get('schema_version', 'MISSING')}")


def fix_pycache():
    print("\n── Clearing __pycache__ ──")
    removed = 0
    for d in Path(".").rglob("__pycache__"):
        if d.is_dir():
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
            removed += 1
    print(f"  Removed {removed} cache dir(s)")


if __name__ == "__main__":
    if "--clean" in sys.argv:
        fix_pycache()
    check_pycache()
    check_file_markers()
    check_imports()
    check_one_paper()
    print("\nIf any ✗ above: your files are stale. Re-copy them, run with --clean, then re-run process_arxiv.py.")