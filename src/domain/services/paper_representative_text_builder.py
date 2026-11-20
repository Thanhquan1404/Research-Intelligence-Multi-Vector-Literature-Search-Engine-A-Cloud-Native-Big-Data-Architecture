"""Domain service constructing representative text for Cross-Encoder joint scoring."""

from __future__ import annotations

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate


class PaperRepresentativeTextBuilder:
    """Builds clean, token-bounded representative text representations for papers."""

    def __init__(self, min_abstract_len: int = 20, max_chars: int = 2000) -> None:
        self._min_abstract_len = min_abstract_len
        self._max_chars = max_chars

    def build_representative_text(self, candidate: MultiVectorSearchCandidate) -> str:
        """Formulate representative text: title + abstract with method fallback."""
        title = candidate.title.strip()
        abstract = candidate.abstract_text.strip()
        method = candidate.method_summary.strip()

        if len(abstract) >= self._min_abstract_len:
            text = f"{title}. {abstract}" if title else abstract
        elif method:
            text = f"{title}. [Methodology] {method}" if title else method
        else:
            text = title or "Scientific Research Paper"

        # Bound character length to avoid Cross-Encoder memory spikes
        if len(text) > self._max_chars:
            text = text[: self._max_chars]

        return text
