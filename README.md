# arXiv Research Intelligence & Distributed Multi-Vector Lakehouse

A production-grade, distributed scientific literature acquisition, structuring, embedding, and multi-vector search platform built with **Clean Architecture**, **Apache Kafka**, **MinIO S3**, **PySpark**, **SPECTER2 (GPU)**, **PostgreSQL + pgvector (HNSW & GIN)**, **PgBouncer**, **FastAPI**, and **React + TypeScript**.

---

## 1. Distributed Infrastructure & Topology

The platform operates across a **3-node Tailscale WireGuard mesh** (or locally on a single machine via Docker Compose):

```mermaid
flowchart LR
    subgraph Client["Presentation Layer"]
        UI["React 19 + Vite Dashboard<br/>(localhost:5173)"]
    end

    subgraph NodeA["Node A — Orchestrator & Compute (macOS)"]
        API["FastAPI Control & Search API<br/>(scripts/run_api.py :8000)"]
        WRK["Standalone Ingestion Worker<br/>(scripts/run_worker.py)"]
        KFK["Apache Kafka KRaft<br/>(:9092 • 3 Topics + DLQ)"]
        CE["Cross-Encoder Reranker<br/>(ms-marco-MiniLM-L6-v2)"]
    end

    subgraph NodeB["Node B — Storage & Vector DB (Ubuntu VM)"]
        MINIO["MinIO S3 Lake (:9000)<br/>raw-arxiv-pdfs + arxiv-parquet-lake"]
        PGB["PgBouncer Pooler (:6432)<br/>Transaction Pooling"]
        PGV["PostgreSQL + pgvector (:5432)<br/>HNSW Cosine + GIN Full-Text"]
    end

    subgraph NodeC["Node C — GPU Inference Host (Windows)"]
        SP2["SPECTER2 TCP Daemon (:9555)<br/>768-dim Scientific Embeddings"]
    end

    UI -->|"/api/v1/*"| API
    WRK -->|"Events"| KFK
    WRK -->|"Raw PDFs & Parquet"| MINIO
    WRK -->|"768-dim Embeddings"| SP2
    WRK -->|"Upsert Vectors"| PGB
    API -->|"Query Embedding"| SP2
    API -->|"Hybrid Dense + Sparse"| PGB
    API -->|"Telemetry"| MINIO
    PGB --> PGV
```

### Core Pipeline & Retrieval Flow
1. **Discovery & Polite PDF Ingestion**: Queries `export.arxiv.org` Atom XML feeds (`cs.AI`, `cs.LG`, `cs.CL`), enforces arXiv rate limits, publishes URL/PDF events to Kafka (`arvix-urls` [2 partitions], `pdf-ready` [4 partitions], `arxiv-dlq` [2 partitions]), and stages raw PDFs to MinIO (`raw-arxiv-pdfs`).
2. **Hierarchical IMRaD Structuring & Quality Gate**: Extracts PDF text (`pypdf`), maps sections to IMRaD roles (`Introduction`, `Methods`, `Results`, `Discussion`), evaluates quality gates (`quarantined` / `flagged` / `accepted`), burns transient raw staging blobs (*Drop-and-Burn*), and commits Snappy-compressed Parquet files to MinIO (`arxiv-parquet-lake`) while emitting `json-extracted` (2 partitions).
3. **Semantic Chunking & SPECTER2 Vectorization**: Reads structured Parquet records via PySpark/PyArrow, performs percentile-based semantic chunking, dispatches text batches over authenticated TCP to the **Node C SPECTER2 GPU daemon** (`768`-dim vectors), and upserts paper + chunk embeddings into **Node B PostgreSQL pgvector** through **PgBouncer**.
4. **Multi-Vector Hybrid Search & Reranking**: `POST /api/v1/search/multi-vector` runs parallel **Dense Abstract** (HNSW), **Dense Methods** (HNSW), and **Sparse BM25** (GIN `ts_rank_cd`) retrieval, fuses dense branches via **Weighted Reciprocal Rank Fusion (RRF)** (`0.4 * abstract + 0.6 * methods`), and reranks candidates with `cross-encoder/ms-marco-MiniLM-L6-v2`.
5. **Fail-Closed Managed Worker**: `scripts/run_worker.py` runs independently from FastAPI, seeds initial configuration from `.env` into `data/worker/worker_settings.json`, and enforces a **5-stage pre-flight readiness gate** (`arXiv API`, `Kafka`, `MinIO`, `PgBouncer/pgvector`, `SPECTER2`) before every cycle—blocking execution and returning HTTP `503` if any required stage is offline.

---

## 2. Clean Architecture Layout

```text
src/
├── domain/          # Pure business entities, repository/service ports, IMRaD & RRF domain services (Zero I/O)
├── application/     # Use cases, pipeline stations, and CQRS vertical-slice DTOs/Handlers/Validators
├── infrastructure/  # Concrete adapters (arXiv HTTP, Kafka, MinIO S3, PySpark, SPECTER2 TCP, pgvector, Tailscale probes)
├── api/             # Thin FastAPI v1 controllers wrapped in standardized ApiResponseEnvelope
└── shared/          # Stateless helpers (encoding repair, text normalization, SHA-1, .env loader)
configs/             # Typed configuration dataclasses & Composition Root (pipeline_dependency_injection_container.py)
scripts/             # Zero-parameter CLI entrypoints (all support --help)
docker/              # Docker Compose stacks, PgBouncer, Nginx gateway, PostgreSQL & Kafka init scripts
web/                 # React 19 + TypeScript + Vite + Tailwind Enterprise Monitoring & Search Dashboard
tests/               # Offline & gateway unittest suite
```

---

## 3. Environment Setup (`.env.example`)

Two ready-to-use configuration profiles are provided in [`.env.example`](.env.example):

```bash
cp .env.example .env
```

- **Scenario A — Run All Locally**: Uncomment the `Scenario A` block in `.env` and start all backing services in Docker on `localhost`:
  ```bash
  docker compose -f docker/docker-compose.yml up -d kafka kafka-setup minio pgvector pgbouncer
  ```
- **Scenario B — Run Distributed (3-Node Tailscale Mesh)**: Fill in `<VM_TAILSCALE_IP>`, `<WINDOWS_TAILSCALE_IP>`, and credentials in `.env`:
  - **Node A**: Start local Kafka broker (`docker compose -f docker/docker-compose.yml up -d kafka kafka-setup`), FastAPI (`scripts/run_api.py`), Ingestion Worker (`scripts/run_worker.py`), and React UI (`web/`).
  - **Node B (Ubuntu VM)**: Host MinIO S3 (`:9000`), PostgreSQL + pgvector (`:5432`), and PgBouncer (`:6432`) initialized with `docker/scripts/init_pgvector.sql` and `docker/scripts/setup_minio_buckets.sh`.
  - **Node C (Windows GPU)**: Start the SPECTER2 TCP inference daemon (`python scripts/run_specter_daemon.py`).

---

## 4. Running the System

### 4.1 Python Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4.2 Start Backend API, Standalone Worker, and Web Dashboard
Open three terminals from the repository root:

```bash
# Terminal 1 — FastAPI Control, Telemetry & Search API (port 8000)
python scripts/run_api.py

# Terminal 2 — Standalone Managed Data Ingestion Worker
python scripts/run_worker.py
# Optional flags: --once (single cycle) | --reset-from-env (restore .env defaults)

# Terminal 3 — React + Vite Dashboard (port 5173 -> proxies /api/v1 to 127.0.0.1:8000)
cd web && npm install && npm run dev
```

Open **`http://localhost:5173`** to access:
- **Overview**: Real-time MinIO/pgvector capacity & cumulative storage growth trajectory.
- **Storage Details**: MinIO bucket breakdown, PostgreSQL table sizes, HNSW & GIN index footprints.
- **Node Health**: Live Tailscale mesh health across Node A, Node B, and Node C.
- **System Topology**: Live 7-link service connectivity diagram & socket inspector.
- **Search**: Live Multi-Vector Hybrid Search (Dense Abstract + Dense Methods + Sparse BM25 + Cross-Encoder) with real-time service readiness.
- **Data Ingestion Management**: Live worker heartbeat, 5-stage fail-closed readiness gate, loop interval/paper limit controls, and cycle execution history.

---

## 5. CLI Scripts Reference (`scripts/`)

Every script supports `-h` / `--help`:

| Script | Purpose |
|---|---|
| `python scripts/run_api.py` | Start the FastAPI ASGI server (`:8000`, Swagger at `/docs`) |
| `python scripts/run_worker.py` | Start the standalone fail-closed Data Ingestion Worker (`--once`, `--reset-from-env`) |
| `python scripts/run_pipeline.py` | Execute a single sequential Stations 1–4 pipeline run |
| `python scripts/run_vectorization.py` | Run Station 5 semantic chunking + SPECTER2 + pgvector upsert |
| `python scripts/run_search.py` | Execute a CLI multi-vector search query |
| `python scripts/run_specter_daemon.py` | Start the GPU/CPU SPECTER2 TCP inference server (Node C) |
| `python scripts/run_dashboard.py` | Launch the Rich terminal telemetry dashboard |
| `python scripts/check_node_health_gateway.py` | Verify zero-fallback Node Health & Mesh Matrix API contracts |
| `python scripts/check_ingestion_worker_gateway.py` | Verify 5-stage fail-closed gating & `/api/v1/worker/*` contracts |

---

## 6. Verification & Tests

```bash
# Run backend unit & contract test suite
.venv/bin/python -m unittest discover -s tests -p "test_*.py" -v

# Run qualified API contract gateways
.venv/bin/python scripts/check_node_health_gateway.py
.venv/bin/python scripts/check_ingestion_worker_gateway.py

# Build frontend production bundle
cd web && npm run build
```
