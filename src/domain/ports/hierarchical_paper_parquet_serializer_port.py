"""Domain port interface for serializing hierarchical IMRaD JSON to Parquet."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class HierarchicalPaperParquetSerializerPort(ABC):
    """Port for converting structured IMRaD documents into Parquet buffers."""

    @abstractmethod
    def serialize_document(self, document: dict[str, Any]) -> bytes:
        """Serialize a structured paper document to Snappy-compressed Parquet bytes."""

    @abstractmethod
    def deserialize_document(self, parquet_bytes: bytes) -> dict[str, Any]:
        """Deserialize Parquet bytes back into document representation."""
