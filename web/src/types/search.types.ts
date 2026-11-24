export type SearchMode = 'popular' | 'vector' | 'semantic' | 'hybrid';

export type IMRaDSection =
  | 'Abstract'
  | 'Introduction'
  | 'Methodology'
  | 'Experiments & Results'
  | 'Discussion & Conclusion';

export interface SearchAcrossSource {
  id: string;
  name: string;
  subtext: string;
  icon: 'document' | 'database' | 'storage' | 'code';
  status: 'active' | 'synced' | 'indexing';
  active: boolean;
  indexedCount: number;
}

export interface PipelineExecutionMetric {
  stage: 'specter2_embedding' | 'pgvector_hnsw' | 'bm25_lexical' | 'weighted_rrf' | 'cross_encoder';
  label: string;
  sublabel: string;
  latencyMs: number;
  node: string;
  status: 'completed' | 'running' | 'idle';
}

export interface SearchResultItem {
  id: string;
  arxivId: string;
  title: string;
  authors: string[];
  abstract: string;
  publishedDate: string;
  primaryCategory: string; // e.g. "cs.AI", "cs.LG", "stat.ML"
  imradSectionMatched: IMRaDSection;
  matchedSnippet: string;
  similarityScore: number; // 0.0 - 1.0 (e.g. 0.984)
  denseRank: number;
  sparseRank: number;
  rrfScore: number;
  crossEncoderScore: number;
  pdfMinioKey: string;
  pdfSizeBytes: number;
  structuredParquetKey: string;
  chunkCount: number;
}

export interface SearchQueryDTO {
  query: string;
  mode: SearchMode;
  selectedSources: string[];
  topK: number;
  minScoreThreshold?: number;
}

export interface SearchPipelineTelemetrySummary {
  totalLatencyMs: number;
  denseCandidatesRetrieved: number;
  sparseCandidatesRetrieved: number;
  fusedCandidatesCount: number;
  rerankedFinalCount: number;
  stages: PipelineExecutionMetric[];
}
