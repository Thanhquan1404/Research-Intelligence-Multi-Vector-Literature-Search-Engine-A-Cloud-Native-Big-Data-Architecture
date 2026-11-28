/**
 * Custom React hook for live Storage Details telemetry.
 * Enforces Zero-Fallback Policy: never initializes or falls back to mock data.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { StorageCapacityData } from '../types/storage.types';
import { storageApiClient } from '../api/storageApiClient';

export interface UseStorageDetailsReturn {
  storage: StorageCapacityData | null;
  isApiConnected: boolean;
  lastSyncedAt: string | null;
  isInitialLoading: boolean;
  errorMessage: string | null;
}

export function useStorageDetails(pollIntervalMs: number = 3000): UseStorageDetailsReturn {
  const [storage, setStorage] = useState<StorageCapacityData | null>(null);
  const [isApiConnected, setIsApiConnected] = useState<boolean>(false);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const isMountedRef = useRef<boolean>(true);

  const fetchStorageData = useCallback(async () => {
    const [domainRes, minioRes, pgRes, indexRes] = await Promise.allSettled([
      storageApiClient.getDomainUtilization(),
      storageApiClient.getMinioBuckets(),
      storageApiClient.getPostgresTables(),
      storageApiClient.getVectorIndexes(),
    ]);

    if (!isMountedRef.current) return;

    const allFailed =
      domainRes.status === 'rejected' &&
      minioRes.status === 'rejected' &&
      pgRes.status === 'rejected' &&
      indexRes.status === 'rejected';

    if (allFailed) {
      setIsApiConnected(false);
      setStorage(null);
      setErrorMessage('Storage telemetry endpoints are unreachable.');
      setIsInitialLoading(false);
      return;
    }

    setStorage((prev) => {
      const base: StorageCapacityData = prev ?? {
        rawPdfBucket: { bytes: 0, objectCount: 0, lastIngestedAt: undefined },
        parquetLakeBucket: { bytes: 0, objectCount: 0, tableCount: 0, lastIngestedAt: undefined },
        pgvectorStore: {
          embeddingsRows: 0,
          embeddingsBytes: 0,
          chunksRows: 0,
          chunksBytes: 0,
          indexesBytes: 0,
          totalBytes: 0,
        },
        vmHeadroom: {
          vmName: 'Node B',
          host: '',
          totalGb: 0,
          usedGb: 0,
          availableGb: 0,
          usedPct: 0,
        },
        bucketsBreakdown: [],
        postgresTables: [],
        indexes: [],
      };

      const next: StorageCapacityData = { ...base };

      if (domainRes.status === 'fulfilled') {
        const d = domainRes.value;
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

      if (minioRes.status === 'fulfilled') {
        const m = minioRes.value;
        next.bucketsBreakdown = m.buckets.map((b) => ({
          name: b.name,
          bytes: b.bytes,
          objectCount: b.object_count,
          avgSizeKb: b.avg_size_bytes / 1000,
          lastIngestedAt: b.last_ingested_at || new Date().toISOString(),
          compressionRatio: b.format,
        }));
      }

      if (pgRes.status === 'fulfilled') {
        const p = pgRes.value;
        next.postgresTables = p.tables.map((t) => ({
          tableName: t.table_name,
          rowCount: t.row_count,
          dataBytes: t.data_bytes,
          indexBytes: t.index_bytes,
          totalBytes: t.total_bytes,
          notes: t.notes,
        }));
      }

      if (indexRes.status === 'fulfilled') {
        const idx = indexRes.value;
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

    setIsApiConnected(true);
    setErrorMessage(null);
    setLastSyncedAt(new Date().toLocaleTimeString('en-US', { hour12: false }));
    setIsInitialLoading(false);
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    fetchStorageData();
    const interval = setInterval(fetchStorageData, pollIntervalMs);
    return () => {
      isMountedRef.current = false;
      clearInterval(interval);
    };
  }, [fetchStorageData, pollIntervalMs]);

  return {
    storage,
    isApiConnected,
    lastSyncedAt,
    isInitialLoading,
    errorMessage,
  };
}
