"""Domain port interface for scientific document embedding models."""

from __future__ import annotations

from typing import Protocol


class SpecterModelEmbeddingPort(Protocol):
    """Port interface for scientific text embedding generation."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate dense embedding vectors for a batch of text strings."""
        ...

    def get_embedding_dimension(self) -> int:
        """Return the dimension of vectors produced by this model (e.g. 768)."""
        ...


class NullSpecterModelEmbedding(SpecterModelEmbeddingPort):
    """Fallback zero-vector generator for testing without loaded weights."""

    def __init__(self, dimension: int = 768) -> None:
        self._dim = dimension

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.0] * self._dim for _ in texts]

    def get_embedding_dimension(self) -> int:
        return self._dim
