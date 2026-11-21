import { StorageCapacityData } from '../types/storage.types';

export const initialMockStorageData: StorageCapacityData = {
  rawPdfBucket: {
    bytes: 14_680_000_000, // 14.68 GB
    quotaBytes: 20_000_000_000, // 20 GB
    usagePct: 73.4, // Warning status (70-85%)
    objectCount: 3512,
  },
  parquetLakeBucket: {
    bytes: 438_000_000, // 438 MB
    quotaBytes: 5_000_000_000, // 5 GB
    usagePct: 8.76,
    tableCount: 3512,
  },
  pgvectorStore: {
    embeddingsRows: 3512,
    embeddingsBytes: 198_000_000, // 198 MB
    chunksRows: 14048,
    chunksBytes: 512_000_000, // 512 MB
    indexesBytes: 118_000_000, // 118 MB (HNSW + GIN)
    totalBytes: 828_000_000, // 828 MB
  },
  vmHeadroom: {
    host: '100.124.35.38 (Ubuntu Linux VM)',
    totalGb: 64.0,
    usedGb: 48.2,
    availableGb: 15.8,
    usedPct: 75.31,
  },
  localStaging: {
    rawPdfCacheMb: 85.4,
    extractedJsonMb: 62.1,
    totalMb: 147.5,
  },
  bucketsBreakdown: [
    {
      name: 'raw-arxiv-pdfs',
      bytes: 14_680_000_000,
      objectCount: 3512,
      avgSizeKb: 4180,
      lastIngestedAt: '2026-11-21T08:09:12Z',
      compressionRatio: 'None (Raw PDF Binary)',
    },
    {
      name: 'arxiv-parquet-lake',
      bytes: 438_000_000,
      objectCount: 3512,
      avgSizeKb: 124.7,
      lastIngestedAt: '2026-11-21T08:09:15Z',
      compressionRatio: 'Snappy Columnar (3.4x)',
    },
    {
      name: 'arxiv-models',
      bytes: 840_000_000,
      objectCount: 2,
      avgSizeKb: 420000,
      lastIngestedAt: '2026-11-19T14:20:00Z',
      compressionRatio: 'PyTorch Checkpoint',
    },
  ],
  postgresTables: [
    {
      tableName: 'arxiv_paper_embeddings',
      rowCount: 3512,
      dataBytes: 198_000_000,
      indexBytes: 74_000_000,
      totalBytes: 272_000_000,
      notes: '768-dim SPECTER2 Paper & Abstract Vectors',
    },
    {
      tableName: 'arxiv_paper_chunks',
      rowCount: 14048,
      dataBytes: 512_000_000,
      indexBytes: 44_000_000,
      totalBytes: 556_000_000,
      notes: 'Semantic sections (Methodology, Experiments)',
    },
  ],
  indexes: [
    {
      indexName: 'idx_arxiv_paper_vector_hnsw',
      tableName: 'arxiv_paper_embeddings',
      type: 'HNSW_COSINE',
      sizeBytes: 38_500_000,
      inMemory: true,
    },
    {
      indexName: 'idx_arxiv_abstract_vector_hnsw',
      tableName: 'arxiv_paper_embeddings',
      type: 'HNSW_COSINE',
      sizeBytes: 35_500_000,
      inMemory: true,
    },
    {
      indexName: 'idx_arxiv_chunks_vector_hnsw',
      tableName: 'arxiv_paper_chunks',
      type: 'HNSW_COSINE',
      sizeBytes: 26_000_000,
      inMemory: true,
    },
    {
      indexName: 'idx_arxiv_paper_fts',
      tableName: 'arxiv_paper_embeddings',
      type: 'GIN_FTS',
      sizeBytes: 18_000_000,
      inMemory: false,
    },
  ],
};
