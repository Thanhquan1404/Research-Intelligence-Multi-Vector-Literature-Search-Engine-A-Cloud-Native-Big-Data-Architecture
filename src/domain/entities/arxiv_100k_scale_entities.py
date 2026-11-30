"""Pure domain entities for Priority Plan 2 (10,000 -> 100,000-paper scaling workflow)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VmDiskCapacitySnapshot:
    """Host filesystem and memory swap snapshot used by the pre-flight safety gate."""

    host: str
    mount_point: str
    total_bytes: int | None
    used_bytes: int | None
    free_bytes: int | None
    swap_total_mb: int | None
    swap_free_mb: int | None
    error_message: str | None = None


@dataclass(frozen=True)
class ScalePreflightResult:
    """Fail-closed pre-flight report before launching 100k corpus ingestion."""

    passed: bool
    vm_disk: VmDiskCapacitySnapshot
    required_free_bytes: int
    existing_pgvector_rows: int
    existing_parquet_objects: int
    existing_raw_pdf_objects: int
    stages_ready: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ArxivDateWindowSlice:
    """Deterministic Atom query slice bounded by category and submittedDate range."""

    category: str
    start_date: str
    end_date: str
    start_offset: int = 0
