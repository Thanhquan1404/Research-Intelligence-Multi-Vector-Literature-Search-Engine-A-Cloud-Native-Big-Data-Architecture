"""Infrastructure adapter: direct in-process SPECTER2 transformer model inference."""

from __future__ import annotations

import hashlib
import logging
import math
from typing import Any

from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.shared.vector_cosine_math import l2_normalize

logger = logging.getLogger(__name__)


class Specter2DirectTransformerAdapter(SpecterModelEmbeddingPort):
    """In-process SPECTER2 model adapter with fail-loud initialization and explicit mock opt-in."""

    def __init__(
        self,
        model_name: str = "allenai/specter2_base",
        adapter_name: str = "allenai/specter2",
        device: str = "auto",
        batch_size: int = 32,
        force_synthetic_fallback: bool = False,
    ) -> None:
        self._model_name = model_name
        self._adapter_name = adapter_name
        self._batch_size = batch_size
        self._force_synthetic = force_synthetic_fallback
        self._model: Any = None
        self._tokenizer: Any = None
        self._device_str = device
        self._resolved_device: str = "cpu"
        self._has_adapter: bool = False
        self._initialized = False

    @property
    def is_model_loaded(self) -> bool:
        """Return True when real transformer weights are loaded into memory."""
        return self._model is not None and self._tokenizer is not None

    @property
    def is_synthetic_mode(self) -> bool:
        """Return True only when explicit offline mock/synthetic fallback was requested."""
        return self._force_synthetic

    def _resolve_device(self) -> str:
        if self._device_str != "auto":
            return self._device_str
        try:
            import torch
            if torch.cuda.is_available():
                return "cuda"
            if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                return "mps"
            return "cpu"
        except ImportError:
            return "cpu"

    def _lazy_init(self) -> None:
        if self._initialized and (self._force_synthetic or self.is_model_loaded):
            return
        if self._force_synthetic:
            self._initialized = True
            logger.warning("SPECTER2 running in explicit synthetic test mode.")
            return

        try:
            from transformers import AutoTokenizer

            dev = self._resolve_device()
            self._tokenizer = AutoTokenizer.from_pretrained(self._model_name)

            try:
                from adapters import AutoAdapterModel

                model = AutoAdapterModel.from_pretrained(self._model_name)
                model.load_adapter(
                    self._adapter_name,
                    source="hf",
                    load_as="proximity",
                    set_active=True,
                )
                model.set_active_adapters("proximity")
                self._model = model.to(dev)
                self._has_adapter = True
            except Exception as adapter_exc:
                logger.warning(
                    "SPECTER2 adapter '%s' unavailable (%s); loading base model '%s' directly.",
                    self._adapter_name,
                    adapter_exc,
                    self._model_name,
                )
                from transformers import AutoModel

                model = AutoModel.from_pretrained(self._model_name)
                self._model = model.to(dev)
                self._has_adapter = False

            self._model.eval()
            self._resolved_device = dev
            self._initialized = True
            logger.info(
                "Loaded real SPECTER2 model '%s' on device '%s' (adapter_active=%s).",
                self._model_name,
                dev,
                self._has_adapter,
            )
        except Exception as exc:
            self._model = None
            self._tokenizer = None
            self._initialized = False
            logger.exception(
                "CRITICAL: Failed to load real SPECTER2 model '%s': %s",
                self._model_name,
                exc,
            )
            raise RuntimeError(
                f"Failed to load SPECTER2 model '{self._model_name}' on device '{self._device_str}': {exc}"
            ) from exc

    def warmup(self) -> dict[str, Any]:
        """Eagerly load and verify real SPECTER2 weights before serving requests."""
        self._lazy_init()
        return {
            "model_name": self._model_name,
            "adapter_name": self._adapter_name,
            "device": self._resolved_device,
            "has_adapter": self._has_adapter,
            "model_loaded": self.is_model_loaded,
            "synthetic_mode": self._force_synthetic,
        }

    def _generate_synthetic_vector(self, text: str, dim: int = 768) -> list[float]:
        """Generate deterministic synthetic vector ONLY for offline unit tests."""
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
        raw_vec: list[float] = []
        for i in range(dim):
            val = math.sin(seed + i * 0.314159) * math.cos(i * 0.173)
            raw_vec.append(val)
        return l2_normalize(raw_vec)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Compute 768-dimensional embeddings for a batch of strings."""
        if not texts:
            return []

        self._lazy_init()
        if self._force_synthetic:
            return [self._generate_synthetic_vector(t) for t in texts]
        if self._model is None or self._tokenizer is None:
            raise RuntimeError(
                f"SPECTER2 model '{self._model_name}' is not initialized; synthetic fallback is disabled."
            )

        import torch

        results: list[list[float]] = []
        for i in range(0, len(texts), self._batch_size):
            batch = texts[i : i + self._batch_size]
            inputs = self._tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            ).to(self._resolved_device)

            with torch.no_grad():
                outputs = self._model(**inputs)
                # First token ([CLS]) embedding
                cls_embeds = outputs.last_hidden_state[:, 0, :].cpu().numpy()
                for vec in cls_embeds:
                    results.append(l2_normalize(vec.tolist()))

        return results

    def get_embedding_dimension(self) -> int:
        return 768
