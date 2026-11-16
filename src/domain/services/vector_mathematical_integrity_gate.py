"""Domain service validating mathematical integrity of embedding vectors."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from src.shared.vector_cosine_math import l2_norm


@dataclass(frozen=True)
class VectorIntegrityGateResult:
    """Outcome of mathematical vector validation."""

    passed: bool
    dimension: int
    norm: float
    reason: str


class VectorMathematicalIntegrityGate:
    """Validates dimensionality, finiteness, and non-zero unit normalization of vectors."""

    def __init__(
        self,
        expected_dimension: int = 768,
        norm_tolerance: float = 1e-4,
    ) -> None:
        self._expected_dim = expected_dimension
        self._norm_tolerance = norm_tolerance

    def validate(self, vector: Sequence[float]) -> VectorIntegrityGateResult:
        """Validate vector dimensionality, NaN/Inf absence, and unit length."""
        dim = len(vector)
        if dim != self._expected_dim:
            return VectorIntegrityGateResult(
                passed=False,
                dimension=dim,
                norm=0.0,
                reason=f"DIMENSIONALITY_MISMATCH: {dim} != {self._expected_dim}",
            )

        for idx, val in enumerate(vector):
            if math.isnan(val):
                return VectorIntegrityGateResult(
                    passed=False,
                    dimension=dim,
                    norm=0.0,
                    reason=f"NAN_DETECTED at index {idx}",
                )
            if not math.isfinite(val):
                return VectorIntegrityGateResult(
                    passed=False,
                    dimension=dim,
                    norm=0.0,
                    reason=f"INFINITY_DETECTED at index {idx}",
                )

        norm = l2_norm(vector)
        if norm == 0.0:
            return VectorIntegrityGateResult(
                passed=False,
                dimension=dim,
                norm=0.0,
                reason="ZERO_VECTOR_FORBIDDEN: norm is 0.0",
            )

        if abs(norm - 1.0) > self._norm_tolerance:
            return VectorIntegrityGateResult(
                passed=False,
                dimension=dim,
                norm=round(norm, 6),
                reason=f"NON_UNIT_NORM: {norm:.6f} differs from 1.0 by > {self._norm_tolerance}",
            )

        return VectorIntegrityGateResult(
            passed=True,
            dimension=dim,
            norm=round(norm, 6),
            reason="PASSED",
        )
