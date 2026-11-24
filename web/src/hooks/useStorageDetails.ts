import { useState, useEffect, useCallback } from 'react';
import { StorageCapacityData } from '../types/storage.types';
import { initialMockStorageData } from '../mock/mockStorageData';
import { storageApiClient } from '../api/storageApiClient';

export type StorageConnectionStatus =
  | 'CONNECTING'
  | 'CONNECTED'
  | 'DEGRADED'
  | 'FALLBACK';

export interface UseStorageDetailsReturn {
  storage: StorageCapacityData;
  connectionStatus: StorageConnectionStatus;
  lastSyncedAt: string | null;
  refresh: () => Promise<void>;
  isInitialLoading: boolean;
}

export function useStorageDetails(pollIntervalMs: number = 3000): UseStorageDetailsReturn {
  const [storage, setStorage] = useState<StorageCapacityData>(initialMockStorageData);
  const [connectionStatus, setConnectionStatus] = useState<StorageConnectionStatus>('CONNECTING');
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [isInitialLoading, setIsInitialLoading] = useState(true);

  const fetchStorageData = useCallback(async () => {
    const [domainRes, minioRes, pgRes, indexRes] = await Promise.allSettled([
      storageApiClient.getDomainUtilization(),
      storageApiClient.getMinioBuckets(),
      storageApiClient.getPostgresTables(),
      storageApiClient.getVectorIndexes(),
    ]);

    let successCount = 0;

    setStorage((prev) => {
      const next: StorageCapacityData = { ...prev };

      // 1. Process Section 1: Storage Domain Utilization
      if (domainRes.status === 'fulfilled') {
        const d = domainRes.value;
        successCount++;

        next.rawPdfBucket = {
          bytes: d.raw_pdf_bucket.bytes,
          objectCount: d.raw_pdf_bucket.object_count,
          lastIngestedAt: d.raw_pdf_bucket.last_ingested_at,
        };

        next.parquetLakeBucket = {
          bytes: d.parquet_lake_bucket.bytes,
          objectCount: d.parquet_lake_bucket.object_count,
          tableCount: d.parquet_lake_bucket.object_count,
          lastIngestedAt: d.parquet_lake_bucket.last_ingested_at,
        };

        next.pgvectorStore = {
          embeddingsRows: d.pgvector_store.embeddings_rows,
          embeddingsBytes: d.pgvector_store.embeddings_bytes,
          chunksRows: d.pgvector_store.chunks_rows,
          chunksBytes: d.pgvector_store.chunks_bytes,
          indexesBytes: d.pgvector_store.indexes_bytes,
          totalBytes: d.pgvector_store.total_bytes,
        };

        if (d.vm_host_disk) {
          next.vmHeadroom = {
            vmName: d.vm_host_disk.vm_name,
            host: d.vm_host_disk.host,
            totalGb: d.vm_host_disk.total_bytes / 1024 ** 3,
            usedGb: d.vm_host_disk.used_bytes / 1024 ** 3,
            availableGb: d.vm_host_disk.available_bytes / 1024 ** 3,
            usedPct: d.vm_host_disk.used_pct,
          };
        }
      }

      // 2. Process Section 2: MinIO Buckets
      if (minioRes.status === 'fulfilled') {
        const m = minioRes.value;
        successCount++;

        next.bucketsBreakdown = m.buckets.map((b) => ({
          name: b.name,
          bytes: b.bytes,
          objectCount: b.object_count,
          avgSizeKb: b.avg_size_bytes / 1000,
          lastIngestedAt: b.last_ingested_at || new Date().toISOString(),
          compressionRatio: b.format,
        }));
      }

      // 3. Process Section 3: PostgreSQL Tables
      if (pgRes.status === 'fulfilled') {
        const p = pgRes.value;
        successCount++;

        next.postgresTables = p.tables.map((t) => ({
          tableName: t.table_name,
          rowCount: t.row_count,
          dataBytes: t.data_bytes,
          indexBytes: t.index_bytes,
          totalBytes: t.total_bytes,
          notes: t.notes,
        }));
      }

      // 4. Process Section 4: Vector & FTS Indexes
      if (indexRes.status === 'fulfilled') {
        const idx = indexRes.value;
        successCount++;

        next.indexes = idx.indexes.map((i) => ({
          indexName: i.index_name,
          tableName: i.table_name,
          type: i.index_type,
          sizeBytes: i.size_bytes,
          inMemory: i.in_memory,
        }));
      }

      return next;
    });

    if (successCount === 4) {
      setConnectionStatus('CONNECTED');
    } else if (successCount > 0) {
      setConnectionStatus('DEGRADED');
    } else {
      setConnectionStatus('FALLBACK');
    }

    setLastSyncedAt(new Date().toLocaleTimeString());
    setIsInitialLoading(false);
  }, []);

  useEffect(() => {
    fetchStorageData();
    const interval = setInterval(fetchStorageData, pollIntervalMs);
    return () => clearInterval(interval);
  }, [fetchStorageData, pollIntervalMs]);

  return {
    storage,
    connectionStatus,
    lastSyncedAt,
    refresh: fetchStorageData,
    isInitialLoading,
  };
}
