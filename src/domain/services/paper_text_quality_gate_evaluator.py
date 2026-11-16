"""Domain service evaluating semantic text quality gates prior to model embedding."""

from __future__ import annotations

import re
from dataclasses import dataclass

_ACADEMIC_WORD_RE = re.compile(r"\b[A-Za-z]{2,}(?:-[A-Za-z]{2,})*\b")


@dataclass(frozen=True)
class TextQualityGateResult:
    """Outcome of pre-transmission text quality evaluation."""

    passed: bool
    token_count: int
    density: float
    reason: str


class PaperTextQualityGateEvaluator:
    """Enforces absolute token floor and information density bounds on section text."""

    def __init__(
        self,
        min_tokens: int = 50,
        min_density: float = 0.80,
    ) -> None:
        self._min_tokens = min_tokens
        self._min_density = min_density

    def evaluate(self, text: str) -> TextQualityGateResult:
        """Validate whether text meets academic token floor and lexical density thresholds."""
        if not text or not text.strip():
            return TextQualityGateResult(
                passed=False,
                token_count=0,
                density=0.0,
                reason="EMPTY_SECTION_TEXT",
            )

        stripped_text = text.strip()
        tokens = _ACADEMIC_WORD_RE.findall(stripped_text)
        token_count = len(tokens)
        alpha_chars = sum(len(t) for t in tokens)
        total_chars = len(stripped_text)

        density = (alpha_chars / total_chars) if total_chars > 0 else 0.0

        if token_count < self._min_tokens:
            return TextQualityGateResult(
                passed=False,
                token_count=token_count,
                density=round(density, 4),
                reason=f"INSUFFICIENT_TOKENS: {token_count} < {self._min_tokens}",
            )

        if density < self._min_density:
            return TextQualityGateResult(
                passed=False,
                token_count=token_count,
                density=round(density, 4),
                reason=f"LOW_INFORMATION_DENSITY: {density:.4f} < {self._min_density:.4f}",
            )

        return TextQualityGateResult(
            passed=True,
            token_count=token_count,
            density=round(density, 4),
            reason="PASSED",
        )
