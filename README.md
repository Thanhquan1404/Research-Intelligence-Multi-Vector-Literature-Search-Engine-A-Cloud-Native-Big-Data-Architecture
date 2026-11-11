# arXiv Raw-Data Acquisition & Structuring Pipeline

Clean Architecture Python pipeline for discovering arXiv AI papers (`cs.AI`, `cs.LG`, `cs.CL`), downloading raw PDFs, extracting section hierarchies and IMRaD roles (`v0.3.2-arxiv`), enforcing quality gates, and auditing extraction quality.

## Project Structure

```text
domain/          Pure business models, ports, section tree, IMRaD mapper, quality gate
application/     Use cases (check_health, ingest_papers, process_papers, audit_papers)
infrastructure/  Adapters (arXiv Atom API client, PDF downloader, pypdf extractor, FS repo, JSONL events)
shared/          Typed Pydantic settings & stateless text/encoding helpers
scripts/         Thin CLI & dashboard entrypoints (every script supports --help)
tests/           Offline stdlib unittest suite (boundaries, CLI --help, domain & use cases)
docs/            Architecture & output JSON schema documentation
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## CLI Scripts (`scripts/`)

Every script accepts `-h` / `--help` with full options, defaults, and examples:

```bash
python scripts/check_health.py --help
python scripts/ingest_arxiv.py --help
python scripts/process_arxiv.py --help
python scripts/run_pipeline.py --help
python scripts/audit_quality.py --help
python scripts/dashboard.py --help
python scripts/web_dashboard.py --help
```

### Common Workflows

```bash
# Run full 3-stage pipeline + post-run quality audit
python scripts/run_pipeline.py --audit

# Offline reprocessing of cached PDFs under data/arxiv_processing/
python scripts/process_arxiv.py --reprocess

# Inspect one processed paper tree or list unknown headings
python scripts/process_arxiv.py --inspect 2611.13912v1
python scripts/process_arxiv.py --dump-unknowns

# Run Quality Audit v5
python scripts/audit_quality.py
python scripts/audit_quality.py --sample

# Launch live Rich terminal or FastAPI SSE dashboard
python scripts/dashboard.py
python scripts/web_dashboard.py --port 8765
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```
