"""Domain entity representing an object stored in S3/MinIO."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ObjectStorageBlobDescriptor:
    """Value object describing object storage location and binary integrity."""

    bucket: str
    key: str
    size_bytes: int
    etag: str = ""
    sha1_hash: str = ""
