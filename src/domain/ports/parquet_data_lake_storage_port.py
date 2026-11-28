"""Domain port interface for analytical Parquet storage in MinIO data lake."""

from __future__ import annotations

from abc import ABC, abstractmethod


class ParquetDataLakeStoragePort(ABC):
    """Port managing long-term columnar Parquet storage in MinIO data lake."""

    @abstractmethod
    def store_parquet(self, bucket: str, key: str, parquet_bytes: bytes) -> str:
        """Write compressed Parquet buffer to analytical lake partition."""

    @abstractmethod
    def read_parquet(self, bucket: str, key: str) -> bytes:
        """Read Parquet buffer from lake."""

    @abstractmethod
    def parquet_exists(self, bucket: str, key: str) -> bool:
        """Check if Parquet partition exists in lake."""

    @abstractmethod
    def delete_parquet(self, bucket: str, key: str) -> bool:
        """Delete Parquet partition from lake (rollback when paper cannot be embedded)."""


class NullParquetDataLakeStorage(ParquetDataLakeStoragePort):
    """Null-object implementation for offline runs."""

    def __init__(self) -> None:
        self._store: dict[tuple[str, str], bytes] = {}

    def store_parquet(self, bucket: str, key: str, parquet_bytes: bytes) -> str:
        self._store[(bucket, key)] = parquet_bytes
        return f"{bucket}/{key}"

    def read_parquet(self, bucket: str, key: str) -> bytes:
        return self._store.get((bucket, key), b"")

    def parquet_exists(self, bucket: str, key: str) -> bool:
        return (bucket, key) in self._store

    def delete_parquet(self, bucket: str, key: str) -> bool:
        return self._store.pop((bucket, key), None) is not None
