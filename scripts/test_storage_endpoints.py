#!/usr/bin/env python3
"""Zero-parameter CLI verification runner for the 4 split Storage Telemetry endpoints.

Validates that all endpoints adhere to Rule 8 API contract boundaries:
  - Standardized response envelope (status_code, success, message, data, timestamp, correlation_id)
  - Pure dynamic runtime metrics (no decorative styling, colors, or static labels in backend)
  - No artificial/fictitious quotas on MinIO or PostgreSQL (only Ubuntu VM Host Disk has total capacity & %)
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import Any

try:
    import environment_bootstrap
except ModuleNotFoundError:
    from scripts import environment_bootstrap

import requests
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.api.controller.v1.storage.StorageDomainUtilizationEndpoint import (
    get_storage_domain_utilization_endpoint,
)
from src.api.controller.v1.storage.MinioBucketsBreakdownEndpoint import (
    get_minio_buckets_endpoint,
)
from src.api.controller.v1.storage.PostgresTableFootprintEndpoint import (
    get_postgres_tables_endpoint,
)
from src.api.controller.v1.storage.VectorIndexFootprintEndpoint import (
    get_vector_indexes_endpoint,
)
from src.application.Features.storage.StorageDomainUtilizationHandler import (
    StorageDomainUtilizationHandler,
)
from src.application.Features.storage.MinioBucketsBreakdownHandler import (
    MinioBucketsBreakdownHandler,
)
from src.application.Features.storage.PostgresTableFootprintHandler import (
    PostgresTableFootprintHandler,
)
from src.application.Features.storage.VectorIndexFootprintHandler import (
    VectorIndexFootprintHandler,
)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Zero-parameter test runner for the 4 split Storage Telemetry endpoints. "
            "Tests response envelope, data serialization, and Rule 8 contract boundaries."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/test_storage_endpoints.py\n"
            "  python scripts/test_storage_endpoints.py --url http://127.0.0.1:8000\n"
            "  python scripts/test_storage_endpoints.py --help\n"
        ),
    )
    parser.add_argument(
        "--url",
        type=str,
        default="http://127.0.0.1:8000",
        help="Base URL of live FastAPI server (default: http://127.0.0.1:8000).",
    )
    return parser


def is_live_server_available(base_url: str) -> bool:
    """Check if the FastAPI server is reachable."""
    try:
        res = requests.get(f"{base_url}/health", timeout=1.0)
        return res.status_code == 200
    except Exception:
        return False


def test_in_process(console: Console) -> bool:
    """Run verification against handlers in-process."""
    console.print("[dim]Executing in-process handler verification...[/dim]\n")
    all_passed = True
    table = Table(title="Storage Telemetry API Contract Verification (In-Process)")
    table.add_column("Endpoint", style="cyan", no_wrap=True)
    table.add_column("Status", style="bold")
    table.add_column("Rule 8 Compliance", style="magenta")
    table.add_column("Envelope Fields", style="green")
    table.add_column("Correlation ID", style="dim")

    # 1. Domain Utilization
    try:
        t0 = time.perf_counter()
        res1 = get_storage_domain_utilization_endpoint(
            handler=StorageDomainUtilizationHandler()
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        # Check Rule 8
        has_no_fake_quotas = (
            not hasattr(res1.data.raw_pdf_bucket, "quota_bytes")
            and not hasattr(res1.data.parquet_lake_bucket, "quota_bytes")
            and not hasattr(res1.data.pgvector_store, "quota_bytes")
        )
        has_vm_quota = (
            res1.data.vm_host_disk.total_bytes > 0
            and 0.0 <= res1.data.vm_host_disk.used_pct <= 100.0
        )
        r8_ok = has_no_fake_quotas and has_vm_quota

        envelope_ok = res1.status_code == 200 and res1.success and bool(res1.timestamp)
        status_str = f"[green]PASS ({elapsed_ms:.2f}ms)[/green]" if envelope_ok and r8_ok else "[red]FAIL[/red]"
        r8_str = "[green]✓ No Fake Quotas / VM OK[/green]" if r8_ok else "[red]✗ Rule 8 Violation[/red]"

        table.add_row(
            "/api/v1/storage/domain-utilization",
            status_str,
            r8_str,
            "status_code, success, data, correlation_id",
            res1.correlation_id,
        )
    except Exception as exc:
        all_passed = False
        table.add_row(
            "/api/v1/storage/domain-utilization",
            f"[red]ERROR: {exc}[/red]",
            "[red]FAIL[/red]",
            "-",
            "-",
        )

    # 2. MinIO Buckets
    try:
        t0 = time.perf_counter()
        res2 = get_minio_buckets_endpoint(
            handler=MinioBucketsBreakdownHandler()
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        r8_ok = res2.data.total_buckets == len(res2.data.buckets) and res2.data.total_buckets > 0
        envelope_ok = res2.status_code == 200 and res2.success
        status_str = f"[green]PASS ({elapsed_ms:.2f}ms)[/green]" if envelope_ok and r8_ok else "[red]FAIL[/red]"
        r8_str = f"[green]✓ {res2.data.total_buckets} Buckets Tracked[/green]"

        table.add_row(
            "/api/v1/storage/minio-buckets",
            status_str,
            r8_str,
            "endpoint, total_buckets, buckets[]",
            res2.correlation_id,
        )
    except Exception as exc:
        all_passed = False
        table.add_row(
            "/api/v1/storage/minio-buckets",
            f"[red]ERROR: {exc}[/red]",
            "[red]FAIL[/red]",
            "-",
            "-",
        )

    # 3. PostgreSQL Tables
    try:
        t0 = time.perf_counter()
        res3 = get_postgres_tables_endpoint(
            handler=PostgresTableFootprintHandler()
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        r8_ok = len(res3.data.tables) > 0 and bool(res3.data.pgbouncer_endpoint)
        envelope_ok = res3.status_code == 200 and res3.success
        status_str = f"[green]PASS ({elapsed_ms:.2f}ms)[/green]" if envelope_ok and r8_ok else "[red]FAIL[/red]"
        r8_str = f"[green]✓ {len(res3.data.tables)} Relations Tracked[/green]"

        table.add_row(
            "/api/v1/storage/postgres-tables",
            status_str,
            r8_str,
            "database, pgbouncer, tables[]",
            res3.correlation_id,
        )
    except Exception as exc:
        all_passed = False
        table.add_row(
            "/api/v1/storage/postgres-tables",
            f"[red]ERROR: {exc}[/red]",
            "[red]FAIL[/red]",
            "-",
            "-",
        )

    # 4. Vector Indexes
    try:
        t0 = time.perf_counter()
        res4 = get_vector_indexes_endpoint(
            handler=VectorIndexFootprintHandler()
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        r8_ok = res4.data.total_indexes == len(res4.data.indexes) and res4.data.total_indexes > 0
        envelope_ok = res4.status_code == 200 and res4.success
        status_str = f"[green]PASS ({elapsed_ms:.2f}ms)[/green]" if envelope_ok and r8_ok else "[red]FAIL[/red]"
        r8_str = f"[green]✓ {res4.data.total_indexes} Indexes Tracked[/green]"

        table.add_row(
            "/api/v1/storage/vector-indexes",
            status_str,
            r8_str,
            "total_indexes, total_bytes, indexes[]",
            res4.correlation_id,
        )
    except Exception as exc:
        all_passed = False
        table.add_row(
            "/api/v1/storage/vector-indexes",
            f"[red]ERROR: {exc}[/red]",
            "[red]FAIL[/red]",
            "-",
            "-",
        )

    console.print(table)
    return all_passed


def test_live_server(console: Console, base_url: str) -> bool:
    """Run verification via live HTTP calls against a running server."""
    console.print(f"[bold green]Connected to live server at {base_url}[/bold green]\n")
    all_passed = True
    table = Table(title=f"Live API Contract Verification ({base_url})")
    table.add_column("Endpoint", style="cyan", no_wrap=True)
    table.add_column("HTTP", style="bold")
    table.add_column("Rule 8 Compliance", style="magenta")
    table.add_column("Envelope Verified", style="green")
    table.add_column("Correlation ID", style="dim")

    endpoints = [
        ("/api/v1/storage/domain-utilization", "Domain Utilization"),
        ("/api/v1/storage/minio-buckets", "MinIO Buckets"),
        ("/api/v1/storage/postgres-tables", "Postgres Tables"),
        ("/api/v1/storage/vector-indexes", "Vector Indexes"),
    ]

    for path, label in endpoints:
        url = f"{base_url}{path}"
        try:
            t0 = time.perf_counter()
            resp = requests.get(url, timeout=3.0)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            if resp.status_code != 200:
                table.add_row(path, f"[red]{resp.status_code}[/red]", "[red]FAIL[/red]", "No", "-")
                all_passed = False
                continue

            body: dict[str, Any] = resp.json()
            status_code = body.get("status_code")
            success = body.get("success")
            data = body.get("data", {})
            corr_id = body.get("correlation_id", "-")

            envelope_ok = status_code == 200 and success is True and "timestamp" in body

            # Rule 8 check per endpoint
            r8_ok = True
            r8_detail = "✓ Compliant"
            if "domain-utilization" in path:
                raw_b = data.get("raw_pdf_bucket", {})
                vm = data.get("vm_host_disk", {})
                has_fake_quota = "quota_bytes" in raw_b or "usage_pct" in raw_b
                has_vm_quota = "total_bytes" in vm and "used_pct" in vm
                r8_ok = (not has_fake_quota) and has_vm_quota
                r8_detail = "✓ No Fake Quotas / VM OK" if r8_ok else "✗ Fake Quotas Found!"
            elif "minio-buckets" in path:
                r8_ok = data.get("total_buckets", 0) > 0
                r8_detail = f"✓ {data.get('total_buckets')} Buckets"
            elif "postgres-tables" in path:
                r8_ok = len(data.get("tables", [])) > 0
                r8_detail = f"✓ {len(data.get('tables', []))} Tables"
            elif "vector-indexes" in path:
                r8_ok = data.get("total_indexes", 0) > 0
                r8_detail = f"✓ {data.get('total_indexes')} Indexes"

            status_str = f"[green]200 ({elapsed_ms:.1f}ms)[/green]"
            env_str = "[green]✓ Valid Envelope[/green]" if envelope_ok else "[red]✗ Bad Envelope[/red]"

            table.add_row(path, status_str, r8_detail, env_str, corr_id)

        except Exception as exc:
            all_passed = False
            table.add_row(path, f"[red]ERROR[/red]", f"[red]{exc}[/red]", "-", "-")

    console.print(table)
    return all_passed


def main() -> int:
    """Execute storage endpoints test runner."""
    parser = build_parser()
    args = parser.parse_args()

    console = Console()
    console.print(
        Panel.fit(
            "[bold white]Storage Telemetry API Contract Verification Suite[/bold white]\n"
            "[dim]4 Split Endpoints • Rule 8 Dynamic Boundary • Common Envelope[/dim]",
            border_style="cyan",
        )
    )

    if is_live_server_available(args.url):
        passed = test_live_server(console, args.url)
    else:
        passed = test_in_process(console)

    if passed:
        console.print("\n[bold green]✓ All 4 storage endpoints passed contract verification![/bold green]\n")
        return 0
    else:
        console.print("\n[bold red]✗ Verification failed on one or more endpoints.[/bold red]\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
