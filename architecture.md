# arXiv Raw-Data Acquisition & Structuring Architecture

This repository implements a pure-arXiv **Clean Architecture** and **Domain-Driven Design (DDD)** pipeline for acquiring AI research papers from arXiv, structuring extracted PDF text into hierarchical IMRaD JSON trees (`v0.3.2-arxiv`), enforcing quality gates, and publishing real-time JSONL observability events.

---

## 1. Clean Architecture Theory & Principles

The system strictly follows Robert C. Martin's **Clean Architecture** dependency inversion rule:
- **Dependency Rule**: Inner layers have zero knowledge of outer layers. Source code dependencies always point **inwards** toward higher-level policies.
- **The Domain is the Core (The Heart)**: The business domain owns its entities, domain services, repository interfaces (`Protocol`), and external service ports. It is completely isolated from external frameworks, HTTP clients, binary parsing libraries, and storage systems.
- **Application Orchestration**: Use cases coordinate data flow to and from entities, invoking domain ports. They are completely decoupled from concrete infrastructure adapters.
- **Infrastructure as Adapters**: Concrete implementations (HTTP clients, PDF parsers, filesystem storage, telemetry writers) reside on the outer rim and implement domain interfaces.
- **Separation of Configuration**: Runtime configurations and the Dependency Injection Composition Root live in `configs/` outside `src/`, ensuring the core system is agnostic to configuration loading mechanisms.
- **One-File, One-Responsibility Principle (SRP)**: Generic bucket files (e.g. `utils`, `helpers`, `base`, `container`, `models`, `ports`) are strictly forbidden. Every file explicitly declares its single concrete technical or domain responsibility.

```text
                               ┌─────────────────────────────┐
                               │     scripts/ (Runners)      │
                               └──────────────┬──────────────┘
                                              │
                               ┌──────────────▼──────────────┐
                               │   configs/ (DI Container)   │
                               └──────────────┬──────────────┘
                                              │
    ┌─────────────────────────────────────────┴─────────────────────────────────────────┐
    │                               src/ (Clean Architecture Core)                      │
    │                                                                                   │
    │   ┌───────────────────────────────────────────────────────────────────────────┐   │
    │   │                  src/infrastructure/ (Adapters & Repos)                   │   │
    │   │                                                                           │   │
    │   │   ┌───────────────────────────────────────────────────────────────────┐   │   │
    │   │   │             src/application/ (Use Cases & Stations)               │   │   │
    │   │   │                                                                   │   │   │
    │   │   │   ┌───────────────────────────────────────────────────────────┐   │   │   │
    │   │   │   │        src/domain/ (Entities, Ports, Repos, Services)     │   │   │   │
    │   │   │   │                                                           │   │   │   │
    │   │   │   └───────────────────────────────────────────────────────────┘   │   │   │
    │   │   │                                                                   │   │   │
    │   │   └───────────────────────────────────────────────────────────────────┘   │   │
    │   │                                                                           │   │
    │   └───────────────────────────────────────────────────────────────────────────┘   │
    │                                                                                   │
    │   ┌───────────────────────────────────────────────────────────────────────────┐   │
    │   │              src/shared/ (Single-Responsibility Utilities)                │   │
    │   └───────────────────────────────────────────────────────────────────────────┘   │
    └───────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Specific Purpose of Each Layer

### Layer 1: Domain (`src/domain/`) — The Heart of the Project
The domain layer encapsulates core business models and invariants with **zero external I/O imports** (`requests`, `pypdf`, `fastapi`, `rich`, `socket`, `urllib`, or disk read/write calls).
- **`entities/`**:
  - `arxiv_paper_metadata.py`: Authoritative metadata parsed from Atom XML feeds (`PaperMetadata`).
  - `hierarchical_paper_section.py`: Hierarchical outline/body section tree node (`Section`).
  - `paper_quality_gate_result.py`: Timestamped quality gate evaluation outcome (`QualityGateResult`).
  - `paper_download_record.py`: Outcome of raw PDF binary acquisition (`IngestRecord`).
- **`repositories/`**:
  - `arxiv_paper_repository_port.py`: Protocol declaring persistence boundaries (`DocumentRepositoryPort`) for manifests, raw PDFs, `v0.3.json`, and batch summaries.
- **`ports/`**:
  - `arxiv_atom_feed_api_port.py`: Protocol for Atom API connectivity and query operations (`ArxivApiPort`).
  - `arxiv_pdf_downloader_port.py`: Protocol for polite PDF binary fetching (`PdfDownloaderPort`).
  - `arxiv_pdf_extractor_port.py`: Protocol for text and section extraction (`PdfExtractorPort`).
  - `pipeline_telemetry_event_emitter_port.py`: Protocol for structured JSONL event logging (`EventEmitterPort`).
- **`services/`**:
  - `imrad_section_role_classifier.py`: Maps headings to canonical IMRaD roles (`introduction`, `methods`, `results`, `discussion`, `back_matter`, `other`) and propagates roles bottom-up and top-down.
  - `arxiv_section_tree_builder.py`: Converts extracted text and bookmarks into hierarchical section trees, extracts inline text tables (`[TABLE_N]`), and eliminates duplicate abstracts.
  - `arxiv_quality_gate_evaluator.py`: Implements quality gates (`accepted`, `flagged`, `quarantined`) and conservative post-filters (`v1.9`).
  - `arxiv_document_quality_auditor.py`: Implements Audit v5 structural regression checks (`DUPLICATE_ABSTRACT`, `ENCODING_CORRUPTION`, `GARBAGE_HEADING_TOP_LEVEL`, `TRUNCATED_HEADING`, `HIGH_OTHER_WITH_GARBAGE`).

---

### Layer 2: Application (`src/application/`) — Orchestration & Stations
The application layer coordinates domain models and ports. It depends strictly on `src.domain` and `src.shared`, with zero imports from `src.infrastructure` or `configs`.

It contains exactly **2 user-facing use cases** and **4 internal pipeline stations**:
- **Use Cases (`src/application/use_cases/`)**:
  - `run_arxiv_pipeline_use_case.py`: Coordinates the sequential pipeline stations, handles stop-on-failure policies, and compiles the batch summary.
  - `run_rich_terminal_dashboard_use_case.py`: Starts the live terminal monitor observing daily JSONL telemetry events.
- **Stations (`src/application/stations/`)**:
  - `pipeline_station_protocol.py`: Defines `StationResult` and the `PipelineStationProtocol` interface.
  - `arxiv_api_connectivity_health_station.py` (**Station 1**): Verifies upstream API connectivity and persists `health_check.json`.
  - `arxiv_paper_ingestion_station.py` (**Station 2**): Queries Atom feeds across configured categories, downloads validated `%PDF` binaries politely, and writes `access_log.json`.
  - `arxiv_paper_structuring_station.py` (**Station 3**): Parses PDFs, resolves IMRaD roles, extracts tables, enforces quality gates, and outputs per-paper `v0.3.json`, `quality_gate.json`, and batch `_summary.json/csv`.
  - `arxiv_quality_audit_station.py` (**Station 4**): Audits structured documents against Audit v5 and asserts the `< 10.0%` error-rate target.

---

### Layer 3: Infrastructure (`src/infrastructure/`) — Adapters
The infrastructure layer delivers concrete implementations of domain repository and service ports:
- **`repositories/`**:
  - `filesystem_arxiv_paper_repository.py`: Filesystem JSON/CSV persistence adapter implementing `DocumentRepositoryPort`.
- **`adapters/`**:
  - `arxiv_atom_api_http_client.py`: HTTP adapter implementing `ArxivApiPort` against `export.arxiv.org` with 429 exponential backoff.
  - `arxiv_pdf_binary_downloader.py`: HTTP downloader implementing `PdfDownloaderPort` with magic byte validation and cache lookup.
  - `pypdf_arxiv_document_extractor.py`: PDF reader adapter implementing `PdfExtractorPort` via `pypdf.PdfReader` with dual outline/text-scan arbitration.
  - `daily_rotating_jsonl_event_emitter.py`: Thread-safe queued JSONL event writer implementing `EventEmitterPort`.
  - `rich_terminal_telemetry_dashboard.py`: Rich terminal UI renderer tailing live pipeline events.

---

### Layer 4: Shared (`src/shared/`) — Stateless Single-Responsibility Utilities
Pure, stateless utility functions strictly separated by function:
- `utf8_cp1251_encoding_repairer.py`: Reverses UTF-8/CP1251 misdecoding produced by `pypdf` on Cyrillic/Greek ligatures.
- `paper_text_normalizer.py`: Normalizes text (lowercasing, whitespace collapsing, punctuation cleanup).
- `outline_heading_fuzzy_matcher.py`: Performs fuzzy comparisons between outline headings and text lines.
- `filesystem_safe_slugifier.py`: Generates bounded alphanumeric filesystem slugs.
- `content_sha1_hasher.py`: Computes short 10-character SHA1 hex digests.

---

### Layer 5: Configuration & Composition Root (`configs/`)
Resides outside `src/` to prevent core logic from binding to configuration loading:
- `filesystem_storage_path_config.py`: Resolves storage paths for `data/`, `health/`, `raw_responses/`, `arxiv_processing/`, and `events/`.
- `arxiv_pipeline_orchestration_config.py`: Typed configuration controlling categories, paper limits, timeouts, thresholds, and station execution switches.
- `rich_terminal_dashboard_config.py`: Configures TUI monitor refresh rate and event buffer depth.
- `pipeline_dependency_injection_container.py`: **Composition Root** that instantiates configs and infrastructure adapters, constructs stations, and provides fully-wired use cases to scripts.

---

### Layer 6: Presentation (`scripts/`) — Zero-Parameter "Dotnet Run" Style
User entrypoints that require zero CLI parameters:
- `scripts/environment_bootstrap.py`: Resolves project root and adds `src/` to `sys.path`.
- `scripts/cli_output_formatter.py`: Formats CLI lines and batch summaries.
- `scripts/run_pipeline.py`: Zero-parameter runner executing `RunArxivPipelineUseCase`. Users adjust behavior by editing `configs/arxiv_pipeline_orchestration_config.py`. Supports `--help`.
- `scripts/run_dashboard.py`: Zero-parameter runner launching `RunRichTerminalDashboardUseCase`. Supports `--help`.

---

## 3. Station Execution Flow

```text
[RunArxivPipelineUseCase.execute()]
      │
      ├─► Station 1: ArxivApiConnectivityHealthStation
      │     └─ Probe export.arxiv.org -> Write data/health/health_check.json
      │
      ├─► Station 2: ArxivPaperIngestionStation
      │     ├─ Discover Atom metadata -> Write data/post_urls/ai_post_urls.json
      │     └─ Download PDFs (respect 3.0s delay, verify %PDF) -> Write data/raw_responses/access_log.json
      │
      ├─► Station 3: ArxivPaperStructuringStation
      │     ├─ Parse cached PDFs (outline + text arbitration)
      │     ├─ Partition sections into Body & References
      │     ├─ Map IMRaD roles with tree inheritance (v1.6.0-arxiv)
      │     ├─ Extract inline tables ([TABLE_N]) & remove duplicate abstracts
      │     ├─ Apply post-filters (v1.9) & evaluate quality gates
      │     ├─ Write data/arxiv_processing/{id}/v0.3.json & quality_gate.json
      │     └─ Write data/arxiv_processing/_summary.json & _summary.csv
      │
      └─► Station 4: ArxivQualityAuditStation
            ├─ Run Audit v5 (5 checks: abstract, encoding, garbage, truncated, high-other)
            └─ Assert error rate < 10.0% target
```

---

## 4. Verification & Testing Standards

The architecture is enforced by an automated AST boundary suite:
1. **Zero I/O in Domain (`tests/test_architecture_boundaries.py`)**: Asserts that `src/domain/` has zero external I/O imports and zero file read/write calls.
2. **Layer Inversion (`tests/test_architecture_boundaries.py`)**: Asserts that `src/application/` imports only from `src.domain` and `src.shared`, never from `src.infrastructure` or `configs`.
3. **No Config Coupling (`tests/test_architecture_boundaries.py`)**: Asserts that `src/` never imports `configs`.
4. **Single Responsibility Naming (`tests/test_architecture_boundaries.py`)**: Asserts that no generic file names (`utils`, `helpers`, `base`, `container`, `models`, `ports`) exist.
5. **CLI Contracts (`tests/test_scripts_cli.py`)**: Asserts that all scripts in `scripts/` respond cleanly to `--help` from any working directory.
