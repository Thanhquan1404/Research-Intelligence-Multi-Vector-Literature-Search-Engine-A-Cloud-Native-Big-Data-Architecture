"""Infrastructure adapter: wraps HuggingFace CrossEncoder (ms-marco-MiniLM-L6-v2) for deep reranking."""

from __future__ import annotations

import logging
from typing import Any, Sequence

from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort
from src.infrastructure.adapters.mock_cross_encoder_reranker_adapter import (
    MockCrossEncoderRerankerAdapter,
)

logger = logging.getLogger(__name__)


class SentenceTransformersCrossEncoderAdapter(CrossEncoderRerankerPort):
    """Adapts sentence-transformers CrossEncoder for joint (query, doc) forward passes.

    Uses ms-marco-MiniLM-L6-v2 with ~90MB RAM footprint.
    Never executes over entire corpus; strictly bounded to candidate quotas (<= 40 candidates).
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L6-v2",
        device: str = "auto",
        batch_size: int = 32,
        fallback_to_mock: bool = False,
    ) -> None:
        self._model_name = model_name
        self._device = self._resolve_device(device)
        self._batch_size = batch_size
        self._fallback_to_mock = fallback_to_mock
        self._model: Any = None
        self._mock_fallback = MockCrossEncoderRerankerAdapter()

    def _resolve_device(self, device_str: str) -> str:
        """Resolve device automatically or validate specified device."""
        if device_str != "auto":
            return device_str

        try:
            import torch

            if torch.backends.mps.is_available():
                return "mps"
            if torch.cuda.is_available():
                return "cuda"
        except Exception:
            pass
        return "cpu"

    def _ensure_model(self) -> Any:
        """Lazy load CrossEncoder model instance."""
        if self._model is not None:
            return self._model

        try:
            from sentence_transformers import CrossEncoder

            logger.info(
                "Loading CrossEncoder '%s' onto device '%s'...",
                self._model_name,
                self._device,
            )
            self._model = CrossEncoder(
                self._model_name,
                device=self._device,
                max_length=512,
            )
            return self._model
        except Exception as e:
            logger.warning(
                "Failed to load sentence_transformers CrossEncoder '%s' (%s).",
                self._model_name,
                e,
            )
            if self._fallback_to_mock:
                logger.info("Engaging MockCrossEncoderRerankerAdapter fallback.")
                return None
            raise RuntimeError(
                f"CrossEncoder '{self._model_name}' could not be initialized: {e}"
            ) from e

    def score_pairs(self, query: str, candidate_texts: Sequence[str]) -> list[float]:
        """Compute Cross-Encoder relevance scores for (query, document) pairs."""
        if not candidate_texts:
            return []

        model = self._ensure_model()
        if model is None:
            return self._mock_fallback.score_pairs(query, candidate_texts)

        try:
            pairs = [[query, text] for text in candidate_texts]
            scores = model.predict(pairs, batch_size=self._batch_size)
            # Convert numpy array or scalar to float list
            if hasattr(scores, "tolist"):
                return [float(x) for x in scores.tolist()]
            return [float(x) for x in scores]
        except Exception as e:
            logger.error("CrossEncoder forward pass failed: %s. Using fallback.", e)
            if self._fallback_to_mock:
                return self._mock_fallback.score_pairs(query, candidate_texts)
            raise
