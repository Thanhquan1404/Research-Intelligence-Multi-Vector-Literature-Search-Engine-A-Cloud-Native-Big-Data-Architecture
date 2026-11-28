/**
 * Custom React hook for Overview page live data management.
 * Coordinates Section 1 (Capacity Dashboard) and Section 2 (Cumulative Storage Growth).
 * Enforces Zero-Fallback Policy: on error, surfaces actual failure without synthetic mock records.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  StorageDomainUtilizationPayload,
  StorageGrowthUnit,
  FormattedStorageGrowthPoint,
} from '../types/storage.types';
import { storageApiClient } from '../api/storageApiClient';

export interface UseOverviewDataReturn {
  domainData: StorageDomainUtilizationPayload | null;
  growthPoints: FormattedStorageGrowthPoint[];
  unit: StorageGrowthUnit;
  setUnit: (unit: StorageGrowthUnit) => void;
  isInitialLoading: boolean;
  isFetching: boolean;
  errorMessage: string | null;
  lastSyncedAt: string | null;
  refresh: () => Promise<void>;
}

export function useOverviewData(): UseOverviewDataReturn {
  const [domainData, setDomainData] = useState<StorageDomainUtilizationPayload | null>(null);
  const [growthPoints, setGrowthPoints] = useState<FormattedStorageGrowthPoint[]>([]);
  const [unit, setUnit] = useState<StorageGrowthUnit>('hours');

  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);
  const [isFetching, setIsFetching] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);

  const isMountedRef = useRef<boolean>(true);

  const fetchOverviewData = useCallback(async () => {
    setIsFetching(true);
    try {
      const [domainRes, growthRes] = await Promise.all([
        storageApiClient.getDomainUtilization(),
        storageApiClient.getStorageGrowthHistory(unit),
      ]);

      if (!isMountedRef.current) return;

      setDomainData(domainRes);

      // Convert bytes to GB with 2 decimal precision
      const formattedPoints: FormattedStorageGrowthPoint[] = growthRes.points.map((p) => {
        const rawGb = roundGb(p.raw_pdf_bytes);
        const totalGb = roundGb(p.total_bytes);
        return {
          time: p.timestamp,
          timestamp: p.timestamp,
          rawPdfGb: rawGb,
          totalGb: totalGb,
          parquetMb: Math.round(p.parquet_lake_bytes / (1024 * 1024)),
          vectorsMb: Math.round(p.pgvector_bytes / (1024 * 1024)),
        };
      });

      setGrowthPoints(formattedPoints);
      setLastSyncedAt(new Date().toLocaleTimeString());
      setErrorMessage(null);
    } catch (err: unknown) {
      if (!isMountedRef.current) return;
      const msg = err instanceof Error ? err.message : 'Failed to query overview telemetry.';
      setDomainData(null);
      setGrowthPoints([]);
      setErrorMessage(msg);
    } finally {
      if (isMountedRef.current) {
        setIsFetching(false);
        setIsInitialLoading(false);
      }
    }
  }, [unit]);

  const roundGb = (bytes: number): number => {
    if (!bytes || bytes <= 0) return 0;
    return Math.round((bytes / (1024 ** 3)) * 100) / 100;
  };

  useEffect(() => {
    isMountedRef.current = true;
    fetchOverviewData();

    // 15-minute polling interval aligns with background CSV sampling
    const intervalId = window.setInterval(fetchOverviewData, 900_000);

    return () => {
      isMountedRef.current = false;
      window.clearInterval(intervalId);
    };
  }, [fetchOverviewData]);

  return {
    domainData,
    growthPoints,
    unit,
    setUnit,
    isInitialLoading,
    isFetching,
    errorMessage,
    lastSyncedAt,
    refresh: fetchOverviewData,
  };
}
