/**
 * API client for interacting with the 4 split Storage Analytics endpoints.
 */

import {
  ApiResponseEnvelope,
  StorageDomainUtilizationPayload,
  MinioBucketsPayload,
  PostgresTablesPayload,
  VectorIndexesPayload,
  StorageGrowthHistoryData,
  StorageGrowthUnit,
} from '../types/storage.types';

async function fetchFromApi<T>(endpoint: string): Promise<T> {
  const res = await fetch(endpoint, {
    headers: {
      Accept: 'application/json',
    },
  });

  if (!res.ok) {
    throw new Error(`HTTP Error ${res.status} on ${endpoint}: ${res.statusText}`);
  }

  const envelope: ApiResponseEnvelope<T> = await res.json();
  if (!envelope.success) {
    throw new Error(envelope.message || `API error returned from ${endpoint}`);
  }

  return envelope.data;
}

export const storageApiClient = {
  /**
   * Section 1: Storage Domain Quota Utilization
   * Endpoint: GET /api/v1/storage/domain-utilization
   */
  async getDomainUtilization(): Promise<StorageDomainUtilizationPayload> {
    return fetchFromApi<StorageDomainUtilizationPayload>(
      '/api/v1/storage/domain-utilization'
    );
  },

  /**
   * Section 2: MinIO S3 Object Storage Buckets
   * Endpoint: GET /api/v1/storage/minio-buckets
   */
  async getMinioBuckets(): Promise<MinioBucketsPayload> {
    return fetchFromApi<MinioBucketsPayload>('/api/v1/storage/minio-buckets');
  },

  /**
   * Section 3: PostgreSQL 17.12 Table Disk Footprint
   * Endpoint: GET /api/v1/storage/postgres-tables
   */
  async getPostgresTables(): Promise<PostgresTablesPayload> {
    return fetchFromApi<PostgresTablesPayload>('/api/v1/storage/postgres-tables');
  },

  /**
   * Section 4: Memory-Mapped Vector & FTS Indexes (Ubuntu VM)
   * Endpoint: GET /api/v1/storage/vector-indexes
   */
  async getVectorIndexes(): Promise<VectorIndexesPayload> {
    return fetchFromApi<VectorIndexesPayload>('/api/v1/storage/vector-indexes');
  },

  /**
   * Cumulative Storage Growth History (Overview Page Section 2)
   * Endpoint: GET /api/v1/storage/growth-history?unit={unit}
   */
  async getStorageGrowthHistory(
    unit: StorageGrowthUnit = 'hours'
  ): Promise<StorageGrowthHistoryData> {
    return fetchFromApi<StorageGrowthHistoryData>(
      `/api/v1/storage/growth-history?unit=${encodeURIComponent(unit)}`
    );
  },
};
