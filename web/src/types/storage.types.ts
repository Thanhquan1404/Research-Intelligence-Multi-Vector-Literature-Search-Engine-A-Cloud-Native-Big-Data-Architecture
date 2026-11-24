export interface ApiResponseEnvelope<T> {
  status_code: number;
  success: boolean;
  message: string;
  data: T;
  timestamp: string;
  correlation_id?: string;
}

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
  type: 'HNSW_COSINE' | 'GIN_FTS' | 'BTREE_PRIMARY' | string;
  sizeBytes: number;
  inMemory?: boolean;
}

export interface StorageCapacityData {
  rawPdfBucket: {
    bytes: number;
    objectCount: number;
    lastIngestedAt?: string;
    quotaBytes?: number;
    usagePct?: number;
  };
  parquetLakeBucket: {
    bytes: number;
    objectCount?: number;
    tableCount?: number;
    lastIngestedAt?: string;
    quotaBytes?: number;
    usagePct?: number;
  };
  pgvectorStore: {
    embeddingsRows: number;
    embeddingsBytes: number;
    chunksRows: number;
    chunksBytes: number;
    indexesBytes: number;
    totalBytes: number;
    quotaBytes?: number;
    usagePct?: number;
  };
  vmHeadroom: {
    vmName: string;
    host: string;
    totalGb: number;
    usedGb: number;
    availableGb: number;
    usedPct: number;
  };
  bucketsBreakdown: BucketDetail[];
  postgresTables: PostgresTableDetail[];
  indexes: IndexDetail[];
}

export interface StorageDomainUtilizationPayload {
  raw_pdf_bucket: {
    bytes: number;
    object_count: number;
    last_ingested_at?: string;
  };
  parquet_lake_bucket: {
    bytes: number;
    object_count: number;
    last_ingested_at?: string;
  };
  pgvector_store: {
    embeddings_rows: number;
    embeddings_bytes: number;
    chunks_rows: number;
    chunks_bytes: number;
    indexes_bytes: number;
    total_bytes: number;
  };
  vm_host_disk?: {
    vm_name: string;
    host: string;
    total_bytes: number;
    used_bytes: number;
    available_bytes: number;
    used_pct: number;
  };
}

export interface MinioBucketsPayload {
  endpoint: string;
  total_buckets: number;
  buckets: Array<{
    name: string;
    bytes: number;
    object_count: number;
    avg_size_bytes: number;
    last_ingested_at?: string;
    format: string;
  }>;
}

export interface PostgresTablesPayload {
  database: string;
  pgbouncer_endpoint: string;
  tables: Array<{
    table_name: string;
    row_count: number;
    data_bytes: number;
    index_bytes: number;
    total_bytes: number;
    notes: string;
  }>;
}

export interface VectorIndexesPayload {
  total_indexes: number;
  total_index_bytes: number;
  indexes: Array<{
    index_name: string;
    table_name: string;
    index_type: string;
    size_bytes: number;
    in_memory?: boolean;
  }>;
}

export type StorageGrowthUnit = '6h' | 'hours' | 'weeks' | 'months' | 'years';

export interface RawStorageGrowthPoint {
  timestamp: string;
  raw_pdf_bytes: number;
  parquet_lake_bytes: number;
  pgvector_bytes: number;
  total_bytes: number;
}

export interface StorageGrowthHistoryData {
  unit: StorageGrowthUnit;
  start_time: string;
  end_time: string;
  total_points: number;
  points: RawStorageGrowthPoint[];
}

export interface FormattedStorageGrowthPoint {
  time: string;
  rawPdfGb: number;
  totalGb: number;
  parquetMb?: number;
  vectorsMb?: number;
  timestamp: string;
}
