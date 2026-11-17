"""Domain service for semantic similarity document chunking using embedding distance metrics."""

from __future__ import annotations

import re
from typing import Callable, Sequence

from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.shared.vector_cosine_math import (
    compute_centroid,
    cosine_similarity,
    l2_normalize,
)

_PROTECTED_ABBREVIATIONS = (
    "e.g.",
    "i.e.",
    "et al.",
    "fig.",
    "eq.",
    "ref.",
    "vol.",
    "no.",
    "dr.",
    "prof.",
    "approx.",
    "vs.",
    "ca.",
    "cf.",
)


class SemanticSimilarityChunker:
    """Partitions long scientific text sections into coherent semantic chunks."""

    def __init__(
        self,
        strategy: str = "percentile",
        percentile: float = 0.90,
        fixed_threshold: float = 0.65,
        min_tokens: int = 50,
        max_tokens: int = 512,
        window_size: int = 1,
    ) -> None:
        self._strategy = strategy
        self._percentile = percentile
        self._fixed_threshold = fixed_threshold
        self._min_tokens = min_tokens
        self._max_tokens = max_tokens
        self._window_size = window_size

    def split_into_sentences(self, text: str) -> list[str]:
        """Split text into sentences while guarding scientific abbreviations."""
        if not text or not text.strip():
            return []

        # Temporarily mask period in known abbreviations while preserving case
        masked = text
        for abbr in _PROTECTED_ABBREVIATIONS:
            pattern = re.compile(re.escape(abbr), flags=re.IGNORECASE)
            masked = pattern.sub(lambda m: m.group(0).replace(".", "__DOT__"), masked)

        # Split on sentence terminals followed by space and capital letter or digit
        raw_sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", masked)
        sentences: list[str] = []
        for s in raw_sentences:
            restored = s.replace("__DOT__", ".").strip()
            if restored:
                sentences.append(restored)

        # Fallback if text has no standard sentence breaks
        if not sentences and text.strip():
            sentences = [text.strip()]
        return sentences

    def chunk_section(
        self,
        arxiv_id: str,
        section_heading: str,
        imrad_role: str,
        text: str,
        embed_fn: Callable[[list[str]], list[list[float]]],
    ) -> list[PaperSemanticChunk]:
        """Segment a section into semantic chunks and compute their embeddings."""
        sentences = self.split_into_sentences(text)
        if not sentences:
            return []

        # If section is very short, emit a single chunk immediately
        total_tokens = sum(len(s.split()) for s in sentences)
        if len(sentences) <= 2 or total_tokens <= self._max_tokens:
            chunk_vec = (
                l2_normalize(embed_fn([text])[0])
                if total_tokens > 0
                else [0.0] * 768
            )
            return [
                PaperSemanticChunk(
                    chunk_id=f"{arxiv_id}_c0",
                    arxiv_id=arxiv_id,
                    section_heading=section_heading,
                    imrad_role=imrad_role,
                    chunk_index=0,
                    chunk_text=text,
                    token_count=total_tokens,
                    vector=chunk_vec,
                )
            ]

        # Embed all individual sentences for similarity analysis
        sentence_vectors = embed_fn(sentences)
        n = len(sentences)

        # Compute consecutive pairwise cosine similarities
        raw_sims = [
            cosine_similarity(sentence_vectors[i], sentence_vectors[i + 1])
            for i in range(n - 1)
        ]

        # Apply sliding window smoothing to avoid thrashing on transition phrases
        smoothed_sims: list[float] = []
        for i in range(len(raw_sims)):
            start_idx = max(0, i - self._window_size)
            end_idx = min(len(raw_sims), i + self._window_size + 1)
            window = raw_sims[start_idx:end_idx]
            smoothed_sims.append(sum(window) / len(window))

        # Determine threshold
        if self._strategy == "percentile" and len(smoothed_sims) >= 4:
            distances = [1.0 - s for s in smoothed_sims]
            sorted_dist = sorted(distances)
            p_idx = int(self._percentile * (len(sorted_dist) - 1))
            threshold_sim = 1.0 - sorted_dist[p_idx]
        else:
            threshold_sim = self._fixed_threshold

        chunks_data: list[tuple[list[str], list[list[float]]]] = []
        curr_sentences = [sentences[0]]
        curr_vectors = [sentence_vectors[0]]
        curr_tokens = len(sentences[0].split())

        for i in range(n - 1):
            next_sent = sentences[i + 1]
            next_vec = sentence_vectors[i + 1]
            next_tokens = len(next_sent.split())
            sim = smoothed_sims[i]

            # Max-Min centroid similarity
            centroid = compute_centroid(curr_vectors)
            centroid_sim = cosine_similarity(next_vec, centroid)

            should_split = False
            # Breakpoint evaluation
            if self._strategy == "max_min":
                min_sim = min(cosine_similarity(next_vec, v) for v in curr_vectors)
                if min_sim < threshold_sim or centroid_sim < threshold_sim:
                    should_split = True
            else:
                if sim < threshold_sim or centroid_sim < threshold_sim:
                    should_split = True

            # Enforce hard length safeguards
            if curr_tokens + next_tokens > self._max_tokens:
                should_split = True
            elif curr_tokens < self._min_tokens:
                should_split = False

            if should_split and curr_tokens >= self._min_tokens:
                chunks_data.append((curr_sentences, curr_vectors))
                curr_sentences = [next_sent]
                curr_vectors = [next_vec]
                curr_tokens = next_tokens
            else:
                curr_sentences.append(next_sent)
                curr_vectors.append(next_vec)
                curr_tokens += next_tokens

        if curr_sentences:
            if chunks_data and curr_tokens < self._min_tokens:
                # Merge small trailing fragment into the previous chunk
                prev_sents, prev_vecs = chunks_data[-1]
                prev_sents.extend(curr_sentences)
                prev_vecs.extend(curr_vectors)
            else:
                chunks_data.append((curr_sentences, curr_vectors))

        # Convert chunk sentence lists into PaperSemanticChunk objects
        chunk_texts = [" ".join(s_list) for s_list, _ in chunks_data]
        chunk_embeddings = embed_fn(chunk_texts)

        results: list[PaperSemanticChunk] = []
        for idx, (chunk_text, chunk_vec) in enumerate(
            zip(chunk_texts, chunk_embeddings)
        ):
            norm_vec = l2_normalize(chunk_vec)
            tokens = len(chunk_text.split())
            results.append(
                PaperSemanticChunk(
                    chunk_id=f"{arxiv_id}_c{idx}",
                    arxiv_id=arxiv_id,
                    section_heading=section_heading,
                    imrad_role=imrad_role,
                    chunk_index=idx,
                    chunk_text=chunk_text,
                    token_count=tokens,
                    vector=norm_vec,
                )
            )
        return results
