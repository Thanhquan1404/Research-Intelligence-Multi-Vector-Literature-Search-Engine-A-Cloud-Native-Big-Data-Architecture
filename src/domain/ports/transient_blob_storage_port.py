"""Domain port interface for staging and burning ephemeral raw PDF binaries."""

from __future__ import annotations

from abc import ABC, abstractmethod


class TransientBlobStoragePort(ABC):
    """Port managing ephemeral raw PDF blobs with Drop-and-Burn guarantees."""

    @abstractmethod
    def put_blob(self, bucket: str, key: str, data: bytes) -> str:
        """Upload raw binary to ephemeral staging."""

    @abstractmethod
    def get_blob_bytes(self, bucket: str, key: str) -> bytes:
        """Fetch raw binary bytes from staging."""

    @abstractmethod
    def burn_blob(self, bucket: str, key: str) -> bool:
        """Permanently delete raw binary the second text extraction is complete."""

    @abstractmethod
    def blob_exists(self, bucket: str, key: str) -> bool:
        """Check if blob exists in staging storage."""


class NullTransientBlobStorage(TransientBlobStoragePort):
    """Null-object implementation for offline or local filesystem execution."""

    def __init__(self) -> None:
        self._memory_blobs: dict[tuple[str, str], bytes] = {}

    def put_blob(self, bucket: str, key: str, data: bytes) -> str:
        self._memory_blobs[(bucket, key)] = data
        return f"{bucket}/{key}"

    def get_blob_bytes(self, bucket: str, key: str) -> bytes:
        return self._memory_blobs.get((bucket, key), b"")

    def burn_blob(self, bucket: str, key: str) -> bool:
        return self._memory_blobs.pop((bucket, key), None) is not None

    def blob_exists(self, bucket: str, key: str) -> bool:
        return (bucket, key) in self._memory_blobs
