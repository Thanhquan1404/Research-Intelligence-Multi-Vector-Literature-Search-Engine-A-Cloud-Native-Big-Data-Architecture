"""Application feature handler: orchestrates multi-vector retrieval, Weighted RRF, and Cross-Encoder reranking."""

from __future__ import annotations

import time
from typing import Sequence

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.DTO.search.MultiVectorSearchResponseDTO import (
    MultiVectorSearchResponseDTO,
    PaperSearchResultItemDTO,
)
from src.application.Features.search.MultiVectorSearchValidator import (
    MultiVectorSearchValidator,
)
from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.ports.cross_encoder_reranker_port import CrossEncoderRerankerPort
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.specter_model_embedding_port import SpecterModelEmbeddingPort
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.search_candidate_quota_policy import (
    SearchCandidateQuotaPolicy,
)
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)


class MultiVectorSearchHandler:
    """CQRS Handler executing the multi-stage multi-vector search pipeline."""

    def __init__(
        self,
        embedding_port: SpecterModelEmbeddingPort,
        retriever_port: MultiVectorPaperRetrieverPort,
        cross_encoder_port: CrossEncoderRerankerPort,
        rrf_service: WeightedReciprocalRankFusionService,
        quota_policy: SearchCandidateQuotaPolicy,
        text_builder: PaperRepresentativeTextBuilder,
        validator: MultiVectorSearchValidator | None = None,
    ) -> None:
        self._embedding_port = embedding_port
        self._retriever_port = retriever_port
        self._cross_encoder_port = cross_encoder_port
        self._rrf_service = rrf_service
        self._quota_policy = quota_policy
        self._text_builder = text_builder
        self._validator = validator or MultiVectorSearchValidator()

    def handle(self, request: MultiVectorSearchRequestDTO) -> MultiVectorSearchResponseDTO:
        """Execute the multi-vector search workflow and return response DTO."""
        total_start = time.perf_counter()
        timings: dict[str, float] = {}

        # 1. Validation
        self._validator.validate(request)
        clean_query = request.query.strip()

        # 2. Dynamic Quota Allocation
        quota = self._quota_policy.evaluate(force_high_load=request.force_high_load)

        # 3. Query Embedding (SPECTER2)
        t0 = time.perf_counter()
        query_vectors = self._embedding_port.embed_texts([clean_query])
        query_vector = query_vectors[0] if query_vectors else [0.0] * 768
        timings["query_embedding_ms"] = (time.perf_counter() - t0) * 1000.0

        # 4. Dense Retrieval (Abstract & Method branches)
        t0 = time.perf_counter()
        abs_candidates = self._retriever_port.search_by_abstract_vector(
            query_vector, limit=quota.dense_quota
        )
        method_candidates = self._retriever_port.search_by_method_vector(
            query_vector, limit=quota.dense_quota
        )
        timings["dense_retrieval_ms"] = (time.perf_counter() - t0) * 1000.0

        # 5. Sparse Retrieval (BM25 Full-Text Match)
        t0 = time.perf_counter()
        sparse_candidates = self._retriever_port.search_by_text_bm25(
            clean_query, limit=quota.sparse_quota
        )
        for rank, sc in enumerate(sparse_candidates, start=1):
            sc.sparse_rank = rank
            sc.add_source_branch("sparse_bm25")
        timings["sparse_retrieval_ms"] = (time.perf_counter() - t0) * 1000.0

        # 6. Weighted Reciprocal Rank Fusion on Dense Candidates
        t0 = time.perf_counter()
        fused_dense = self._rrf_service.fuse(
            abs_candidates, method_candidates, limit=quota.dense_quota
        )
        timings["rrf_fusion_ms"] = (time.perf_counter() - t0) * 1000.0

        # 7. Merge Dense & Sparse Candidate Pool (deduplicate by arxiv_id)
        candidate_pool: dict[str, MultiVectorSearchCandidate] = {}
        for c in fused_dense:
            candidate_pool[c.arxiv_id] = c

        for sc in sparse_candidates:
            if sc.arxiv_id in candidate_pool:
                existing = candidate_pool[sc.arxiv_id]
                existing.sparse_rank = sc.sparse_rank
                existing.sparse_score = sc.sparse_score
                existing.add_source_branch("sparse_bm25")
            else:
                candidate_pool[sc.arxiv_id] = sc

        candidates = list(candidate_pool.values())[: quota.total_quota]

        # 8. Representative Text Formulation
        for cand in candidates:
            cand.representative_text = self._text_builder.build_representative_text(cand)

        # 9. Cross-Encoder Reranking (or overload bypass)
        t0 = time.perf_counter()
        if not quota.bypass_cross_encoder and candidates:
            texts = [c.representative_text for c in candidates]
            scores = self._cross_encoder_port.score_pairs(clean_query, texts)
            for cand, score in zip(candidates, scores):
                cand.cross_encoder_score = float(score)

            # Sort descending by Cross-Encoder score
            reranked = sorted(candidates, key=lambda c: c.cross_encoder_score, reverse=True)
        else:
            # Overload fallback: sort by dense RRF score + sparse contribution
            reranked = sorted(
                candidates,
                key=lambda c: (c.dense_rrf_score + 0.1 * (1.0 / (c.sparse_rank or 999))),
                reverse=True,
            )
        timings["cross_encoder_ms"] = (time.perf_counter() - t0) * 1000.0

        # Assign 1-based final ranks
        for rank, cand in enumerate(reranked, start=1):
            cand.final_rank = rank

        timings["total_ms"] = (time.perf_counter() - total_start) * 1000.0

        # 10. Map top-K to Response DTO
        top_k = min(request.top_k, len(reranked))
        result_items = []
        for c in reranked[:top_k]:
            distances = [
                d
                for d in (c.dense_abstract_distance, c.dense_method_distance)
                if d is not None
            ]
            similarity_score = (
                round(max(0.0, min(1.0, 1.0 - min(distances))), 4)
                if distances
                else None
            )
            result_items.append(
                PaperSearchResultItemDTO(
                    arxiv_id=c.arxiv_id,
                    title=c.title,
                    primary_category=c.primary_category,
                    abstract_snippet=(
                        c.abstract_text[:280] + "..."
                        if len(c.abstract_text) > 280
                        else c.abstract_text
                    ),
                    abstract_text=c.abstract_text,
                    chunk_count=c.chunk_count,
                    similarity_score=similarity_score,
                    ingested_at_utc=c.ingested_at_utc,
                    dense_abstract_rank=c.dense_abstract_rank,
                    dense_method_rank=c.dense_method_rank,
                    dense_rrf_score=c.dense_rrf_score,
                    sparse_rank=c.sparse_rank,
                    sparse_score=c.sparse_score,
                    cross_encoder_score=c.cross_encoder_score,
                    final_rank=c.final_rank,
                )
            )

        return MultiVectorSearchResponseDTO(
            query=clean_query,
            top_k=top_k,
            quota_tier=quota.tier,
            candidates_evaluated=len(candidates),
            cross_encoder_bypassed=quota.bypass_cross_encoder,
            timings_ms={k: round(v, 2) for k, v in timings.items()},
            results=result_items,
        )
