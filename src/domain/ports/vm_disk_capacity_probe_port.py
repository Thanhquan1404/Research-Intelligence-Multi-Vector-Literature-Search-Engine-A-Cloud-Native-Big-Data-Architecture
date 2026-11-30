"""Pure domain port for probing remote storage host disk headroom and swap safety."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.domain.entities.arxiv_100k_scale_entities import VmDiskCapacitySnapshot


@runtime_checkable
class VmDiskCapacityProbePort(Protocol):
    """Port interface for inspecting storage host filesystem and swap headroom."""

    def probe_disk_and_swap(self) -> VmDiskCapacitySnapshot:
        """Return live root filesystem byte headroom and swap allocation telemetry."""
        ...
