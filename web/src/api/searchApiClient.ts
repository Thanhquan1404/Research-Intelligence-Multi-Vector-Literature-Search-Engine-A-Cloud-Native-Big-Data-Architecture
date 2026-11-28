/**
 * Zero-Fallback REST API client for POST /api/v1/search/multi-vector.
 * Unwraps standardized ApiResponseEnvelope and throws on HTTP/network errors.
 */

import {
  MultiVectorSearchResponse,
  SearchResultItem,
} from '../types/search.types';

interface ApiResponseEnvelope<T> {
  status_code: number;
  success: boolean;
  message: string;
  data: T;
  timestamp: string;
  correlation_id?: string | null;
}

interface RawSearchResultItem {
  arxiv_id: string;
  title: string;
  primary_category: string;
  abstract_snippet: string;
  abstract_text: string;
  chunk_count: number;
  similarity_score: number | null;
  ingested_at_utc: string | null;
  dense_abstract_rank: number | null;
  dense_method_rank: number | null;
  dense_rrf_score: number;
  sparse_rank: number | null;
  sparse_score: number;
  cross_encoder_score: number;
  final_rank: number;
}

interface RawMultiVectorSearchResponse {
  query: string;
  top_k: number;
  quota_tier: string;
  candidates_evaluated: number;
  cross_encoder_bypassed: boolean;
  timings_ms: Record<string, number>;
  results: RawSearchResultItem[];
}

function mapResultItem(raw: RawSearchResultItem): SearchResultItem {
  return {
    arxivId: raw.arxiv_id,
    title: raw.title,
    primaryCategory: raw.primary_category,
    abstractSnippet: raw.abstract_snippet,
    abstractText: raw.abstract_text || raw.abstract_snippet,
    chunkCount: raw.chunk_count ?? 0,
    similarityScore: raw.similarity_score ?? null,
    ingestedAtUtc: raw.ingested_at_utc ?? null,
    denseAbstractRank: raw.dense_abstract_rank ?? null,
    denseMethodRank: raw.dense_method_rank ?? null,
    denseRrfScore: raw.dense_rrf_score ?? 0,
    sparseRank: raw.sparse_rank ?? null,
    sparseScore: raw.sparse_score ?? 0,
    crossEncoderScore: raw.cross_encoder_score ?? 0,
    finalRank: raw.final_rank,
  };
}

export const searchApiClient = {
  async searchMultiVector(
    query: string,
    topK: number = 10,
    forceHighLoad: boolean = false
  ): Promise<MultiVectorSearchResponse> {
    const res = await fetch('/api/v1/search/multi-vector', {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        query: query.trim(),
        top_k: topK,
        force_high_load: forceHighLoad,
      }),
    });

    if (!res.ok) {
      let detail = res.statusText;
      try {
        const errBody = await res.json();
        detail = errBody?.detail || errBody?.message || detail;
      } catch {
        // Keep statusText
      }
      throw new Error(`HTTP ${res.status}: ${detail}`);
    }

    const envelope: ApiResponseEnvelope<RawMultiVectorSearchResponse> = await res.json();
    if (!envelope.success || !envelope.data) {
      throw new Error(envelope.message || 'Multi-vector search returned an empty payload.');
    }

    return {
      query: envelope.data.query,
      topK: envelope.data.top_k,
      quotaTier: envelope.data.quota_tier,
      candidatesEvaluated: envelope.data.candidates_evaluated,
      crossEncoderBypassed: envelope.data.cross_encoder_bypassed,
      timingsMs: envelope.data.timings_ms || {},
      results: (envelope.data.results || []).map(mapResultItem),
    };
  },
};
