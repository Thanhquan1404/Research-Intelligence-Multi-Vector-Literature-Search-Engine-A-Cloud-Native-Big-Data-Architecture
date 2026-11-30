"""Infrastructure adapter probing remote Node B Ubuntu VM root disk and swap capacity."""

from __future__ import annotations

import os
import re
import subprocess

from src.domain.entities.arxiv_100k_scale_entities import VmDiskCapacitySnapshot
from src.domain.ports.vm_disk_capacity_probe_port import VmDiskCapacityProbePort


class SshVmDiskCapacityProbeAdapter(VmDiskCapacityProbePort):
    """Probes Node B Ubuntu VM root filesystem and swap memory via SSH + expect."""

    def __init__(
        self,
        host: str | None = None,
        ssh_user: str | None = None,
        ssh_password: str | None = None,
        timeout_seconds: int = 8,
    ) -> None:
        self._host = host or os.getenv("VM_HOST", "100.124.35.38")
        self._user = ssh_user or os.getenv("VM_SSH_USER", "ngan-ubuntu-cloudstorage")
        self._password = ssh_password or os.getenv("VM_SSH_PASSWORD", "")
        self._timeout = max(2, int(timeout_seconds))

    def probe_disk_and_swap(self) -> VmDiskCapacitySnapshot:
        """Query `df -B1 /` and `free -m` on Node B Ubuntu VM."""
        cmd = "df -B1 / && free -m"
        expect_script = f"""
set timeout {self._timeout}
spawn ssh -o StrictHostKeyChecking=no -o ConnectTimeout=4 {self._user}@{self._host} "{cmd}"
expect {{
    "password:" {{
        send "{self._password}\\r"
        exp_continue
    }}
    eof
}}
"""
        try:
            proc = subprocess.run(
                ["expect", "-c", expect_script],
                capture_output=True,
                text=True,
                timeout=self._timeout + 3,
                check=False,
            )
            stdout = proc.stdout or ""
            return self._parse_output(stdout)
        except Exception as exc:
            return VmDiskCapacitySnapshot(
                host=self._host,
                mount_point="/",
                total_bytes=None,
                used_bytes=None,
                free_bytes=None,
                swap_total_mb=None,
                swap_free_mb=None,
                error_message=f"{type(exc).__name__}: {exc}",
            )

    def _parse_output(self, stdout: str) -> VmDiskCapacitySnapshot:
        total_bytes = used_bytes = free_bytes = None
        swap_total_mb = swap_free_mb = None

        df_match = re.search(
            r"^\S+\s+(\d+)\s+(\d+)\s+(\d+)\s+\d+%\s+/\s*$",
            stdout,
            re.MULTILINE,
        )
        if df_match:
            total_bytes = int(df_match.group(1))
            used_bytes = int(df_match.group(2))
            free_bytes = int(df_match.group(3))

        swap_match = re.search(r"^Swap:\s+(\d+)\s+\d+\s+(\d+)", stdout, re.MULTILINE)
        if swap_match:
            swap_total_mb = int(swap_match.group(1))
            swap_free_mb = int(swap_match.group(2))

        err = None if free_bytes is not None else "Could not parse df -B1 / output from Node B VM."
        return VmDiskCapacitySnapshot(
            host=self._host,
            mount_point="/",
            total_bytes=total_bytes,
            used_bytes=used_bytes,
            free_bytes=free_bytes,
            swap_total_mb=swap_total_mb,
            swap_free_mb=swap_free_mb,
            error_message=err,
        )
