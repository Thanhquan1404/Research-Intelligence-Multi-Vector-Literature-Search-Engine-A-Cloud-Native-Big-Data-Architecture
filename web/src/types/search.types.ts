/**
 * Strict TypeScript domain contracts for the Multi-Vector Search Engine.
 * Aligns 1-to-1 with POST /api/v1/search/multi-vector and live Node Health telemetry.
 */

export interface SearchServiceStatusItem {
  id: 'fastapi' | 'pgvector' | 'minio' | 'specter2';
  name: string;
  nodeLabel: string;
  status: 'UP' | 'DOWN' | 'UNKNOWN';
  latencyMs: number | null;
  critical: boolean;
}

export interface SearchResultItem {
  arxivId: string;
  title: string;
  primaryCategory: string;
  abstractSnippet: string;
  abstractText: string;
  chunkCount: number;
  similarityScore: number | null;
  ingestedAtUtc: string | null;
  denseAbstractRank: number | null;
  denseMethodRank: number | null;
  denseRrfScore: number;
  sparseRank: number | null;
  sparseScore: number;
  crossEncoderScore: number;
  finalRank: number;
}

export interface MultiVectorSearchResponse {
  query: string;
  topK: number;
  quotaTier: string;
  candidatesEvaluated: number;
  crossEncoderBypassed: boolean;
  timingsMs: Record<string, number>;
  results: SearchResultItem[];
}
