export interface BucketDetail {
  name: string;
  bytes: number;
  objectCount: number;
  avgSizeKb: number;
  lastIngestedAt: string;
  compressionRatio?: string;
}

export interface PostgresTableDetail {
  tableName: string;
  rowCount: number;
  dataBytes: number;
  indexBytes: number;
  totalBytes: number;
  notes: string;
}

export interface IndexDetail {
  indexName: string;
  tableName: string;
  type: 'HNSW_COSINE' | 'GIN_FTS' | 'BTREE_PRIMARY';
  sizeBytes: number;
  inMemory: boolean;
}

export interface StorageCapacityData {
  rawPdfBucket: {
    bytes: number;
    quotaBytes: number;
    usagePct: number;
    objectCount: number;
  };
  parquetLakeBucket: {
    bytes: number;
    quotaBytes: number;
    usagePct: number;
    tableCount: number;
  };
  pgvectorStore: {
    embeddingsRows: number;
    embeddingsBytes: number;
    chunksRows: number;
    chunksBytes: number;
    indexesBytes: number;
    totalBytes: number;
  };
  vmHeadroom: {
    host: string;
    totalGb: number;
    usedGb: number;
    availableGb: number;
    usedPct: number;
  };
  localStaging: {
    rawPdfCacheMb: number;
    extractedJsonMb: number;
    totalMb: number;
  };
  bucketsBreakdown: BucketDetail[];
  postgresTables: PostgresTableDetail[];
  indexes: IndexDetail[];
}
