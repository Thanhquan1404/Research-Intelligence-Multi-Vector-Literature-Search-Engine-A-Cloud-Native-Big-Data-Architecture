"""Stateless mathematical functions for vector normalization, cosine metrics, and centroids."""

from __future__ import annotations

import math
from typing import Sequence


def dot_product(v1: Sequence[float], v2: Sequence[float]) -> float:
    """Compute standard dot product between two float vectors."""
    return sum(a * b for a, b in zip(v1, v2))


def l2_norm(v: Sequence[float]) -> float:
    """Compute Euclidean (L2) norm of a vector."""
    return math.sqrt(sum(x * x for x in v))


def l2_normalize(v: Sequence[float]) -> list[float]:
    """Normalize vector to unit length (||v||_2 = 1.0). Returns zeros if vector has zero norm."""
    norm = l2_norm(v)
    if norm == 0.0 or math.isnan(norm):
        return [0.0] * len(v)
    return [x / norm for x in v]


def cosine_similarity(v1: Sequence[float], v2: Sequence[float]) -> float:
    """Compute cosine similarity in range [-1.0, 1.0]."""
    norm1 = l2_norm(v1)
    norm2 = l2_norm(v2)
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    val = dot_product(v1, v2) / (norm1 * norm2)
    # Clamp for numerical floating point stability
    return max(-1.0, min(1.0, val))


def cosine_distance(v1: Sequence[float], v2: Sequence[float]) -> float:
    """Compute cosine distance (1.0 - cosine_similarity), in range [0.0, 2.0]."""
    return 1.0 - cosine_similarity(v1, v2)


def compute_centroid(vectors: Sequence[Sequence[float]]) -> list[float]:
    """Calculate mean centroid vector across a collection of vectors."""
    if not vectors:
        return []
    dim = len(vectors[0])
    count = float(len(vectors))
    centroid = [0.0] * dim
    for vec in vectors:
        for i in range(dim):
            centroid[i] += vec[i]
    return [c / count for c in centroid]
