"""Infrastructure adapter: Active fail-closed pre-flight readiness prober for all 5 pipeline stages."""

from __future__ import annotations

import os
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from src.domain.entities.ingestion_worker_state import (
    PipelineReadinessReport,
    PipelineStageProbeResult,
)
from src.domain.ports.pipeline_stage_readiness_prober_port import (
    PipelineStageReadinessProberPort,
)
from src.shared.dot_env_file_loader import load_dot_env


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_host_port(endpoint: str, default_port: int) -> tuple[str, int]:
    cleaned = endpoint.strip()
    if "://" in cleaned:
        cleaned = cleaned.split("://", 1)[1]
    cleaned = cleaned.split("/", 1)[0]
    if "," in cleaned:
        cleaned = cleaned.split(",", 1)[0].strip()
    if ":" in cleaned:
        host, port_str = cleaned.rsplit(":", 1)
        try:
            return host.strip() or "127.0.0.1", int(port_str)
        except ValueError:
            return host.strip() or "127.0.0.1", default_port
    return cleaned or "127.0.0.1", default_port


class PipelineStageReadinessProberAdapter(PipelineStageReadinessProberPort):
    """Actively probes arXiv API, Kafka (per KAFKA_ENABLED), MinIO, pgvector, and SPECTER2.

    Enforces Zero-Fallback Policy: down or skipped stages strictly return latency_ms=None.
    """

    def __init__(
        self,
        *,
        arxiv_api_url: str | None = None,
        kafka_enabled: bool | None = None,
        kafka_bootstrap_servers: str | None = None,
        minio_endpoint: str | None = None,
        pgvector_host: str | None = None,
        pgvector_port: int | None = None,
        specter_host: str | None = None,
        specter_port: int | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        load_dot_env()
        self._arxiv_api_url = arxiv_api_url or "https://export.arxiv.org/api/query?search_query=cat:cs.AI&max_results=1"
        self._kafka_enabled = (
            kafka_enabled
            if kafka_enabled is not None
            else os.getenv("KAFKA_ENABLED", "false").lower() in ("true", "1", "yes")
        )
        self._kafka_bootstrap = kafka_bootstrap_servers or os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self._minio_endpoint = minio_endpoint or os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self._pgvector_host = pgvector_host or os.getenv("PGVECTOR_HOST", "localhost")
        self._pgvector_port = (
            pgvector_port
            if pgvector_port is not None
            else int(os.getenv("PGVECTOR_PORT", "5432"))
        )
        self._specter_host = specter_host or os.getenv("SPECTER_HOST", "127.0.0.1")
        self._specter_port = (
            specter_port
            if specter_port is not None
            else int(os.getenv("SPECTER_PORT", "9555"))
        )
        self._timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("INGESTION_WORKER_PROBE_TIMEOUT_SECONDS", "2.5"))
        )

    def _probe_tcp(self, stage_id: str, host: str, port: int) -> PipelineStageProbeResult:
        checked_at = _utc_now_iso()
        t0 = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout=self._timeout):
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return PipelineStageProbeResult(
                    stage_id=stage_id,
                    target_host=host,
                    target_port=port,
                    status="UP",
                    latency_ms=latency_ms,
                    checked_at_utc=checked_at,
                )
        except socket.timeout:
            return PipelineStageProbeResult(
                stage_id=stage_id,
                target_host=host,
                target_port=port,
                status="DOWN",
                latency_ms=None,
                error_code="CONNECTION_TIMEOUT",
                error_message=f"TCP connection to {host}:{port} timed out after {self._timeout}s",
                checked_at_utc=checked_at,
            )
        except OSError as exc:
            return PipelineStageProbeResult(
                stage_id=stage_id,
                target_host=host,
                target_port=port,
                status="DOWN",
                latency_ms=None,
                error_code="CONNECTION_REFUSED",
                error_message=f"Cannot reach {host}:{port}: {exc}",
                checked_at_utc=checked_at,
            )

    def _probe_arxiv_http(self) -> PipelineStageProbeResult:
        checked_at = _utc_now_iso()
        host, port = _parse_host_port(self._arxiv_api_url, 443)
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(
                self._arxiv_api_url,
                method="HEAD",
                headers={"User-Agent": "AITrendPredictionViaArxivNews/1.0"},
            )
            with urllib.request.urlopen(req, timeout=max(self._timeout, 4.0)) as resp:
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                if 200 <= resp.status < 400:
                    return PipelineStageProbeResult(
                        stage_id="arxiv_api",
                        target_host=host,
                        target_port=port,
                        status="UP",
                        latency_ms=latency_ms,
                        checked_at_utc=checked_at,
                    )
                return PipelineStageProbeResult(
                    stage_id="arxiv_api",
                    target_host=host,
                    target_port=port,
                    status="DOWN",
                    latency_ms=None,
                    error_code=f"HTTP_{resp.status}",
                    error_message=f"arXiv API returned unexpected HTTP {resp.status}",
                    checked_at_utc=checked_at,
                )
        except urllib.error.HTTPError as exc:
            # arXiv occasionally rejects HEAD with 405; treat 405 as reachable gateway
            if exc.code == 405:
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return PipelineStageProbeResult(
                    stage_id="arxiv_api",
                    target_host=host,
                    target_port=port,
                    status="UP",
                    latency_ms=latency_ms,
                    checked_at_utc=checked_at,
                )
            return PipelineStageProbeResult(
                stage_id="arxiv_api",
                target_host=host,
                target_port=port,
                status="DOWN",
                latency_ms=None,
                error_code=f"HTTP_{exc.code}",
                error_message=f"arXiv API HTTP error: {exc}",
                checked_at_utc=checked_at,
            )
        except Exception as exc:
            return PipelineStageProbeResult(
                stage_id="arxiv_api",
                target_host=host,
                target_port=port,
                status="DOWN",
                latency_ms=None,
                error_code="HTTP_UNREACHABLE",
                error_message=f"arXiv API probe failed: {exc}",
                checked_at_utc=checked_at,
            )

    def probe_all_stages(self) -> PipelineReadinessReport:
        """Probe all 5 stages and return consolidated fail-closed readiness."""
        checked_at = _utc_now_iso()
        stages: list[PipelineStageProbeResult] = []

        # 1. arXiv Atom API
        stages.append(self._probe_arxiv_http())

        # 2. Kafka Broker (strictly follows KAFKA_ENABLED in .env)
        kafka_host, kafka_port = _parse_host_port(self._kafka_bootstrap, 9092)
        if self._kafka_enabled:
            stages.append(self._probe_tcp("kafka", kafka_host, kafka_port))
        else:
            stages.append(
                PipelineStageProbeResult(
                    stage_id="kafka",
                    target_host=kafka_host,
                    target_port=kafka_port,
                    status="SKIPPED",
                    latency_ms=None,
                    error_code=None,
                    error_message="KAFKA_ENABLED=false in .env",
                    checked_at_utc=checked_at,
                )
            )

        # 3. MinIO S3 Object Storage (Node B)
        minio_host, minio_port = _parse_host_port(self._minio_endpoint, 9000)
        stages.append(self._probe_tcp("minio", minio_host, minio_port))

        # 4. PostgreSQL / PgBouncer + pgvector (Node B)
        stages.append(self._probe_tcp("pgvector", self._pgvector_host, self._pgvector_port))

        # 5. SPECTER2 GPU Inference Daemon (Node C)
        stages.append(self._probe_tcp("specter2", self._specter_host, self._specter_port))

        failed_stage_ids = [s.stage_id for s in stages if s.status == "DOWN"]
        return PipelineReadinessReport(
            is_ready=len(failed_stage_ids) == 0,
            checked_at_utc=checked_at,
            stages=stages,
            failed_stage_ids=failed_stage_ids,
        )
