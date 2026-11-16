"""Quality-gate evaluation outcome entity for structured arXiv papers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class QualityGateResult:
    """Quality-gate evaluation result for a structured arXiv paper."""

    status: str
    validation_reasons: list[str]
    metrics: dict[str, Any]
    evaluated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "validation_reasons": self.validation_reasons,
            "metrics": self.metrics,
            "evaluated_at": self.evaluated_at,
        }
