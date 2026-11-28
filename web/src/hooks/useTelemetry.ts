import { useState, useEffect } from 'react';
import { initialMockStorageData } from '../mock/mockStorageData';
import { initialMockNodeHealthData } from '../mock/mockNodeHealthData';
import { mockStorageGrowthHistory } from '../mock/mockTelemetryData';
import { TelemetrySnapshot } from '../types/telemetry.types';
import { getPercentageStatus } from '../utils/statusColors';

export function useTelemetry(intervalMs: number = 2000) {
  const [snapshot, setSnapshot] = useState<TelemetrySnapshot>(() => ({
    timestamp: new Date().toLocaleTimeString(),
    globalStatus: 'WARNING',
    storage: initialMockStorageData,
    nodes: initialMockNodeHealthData,
    growthHistory: mockStorageGrowthHistory,
    activeWarningMessage: 'MinIO storage at 73.4% capacity. Pruning recommended.',
  }));

  useEffect(() => {
    let tick = 0;
    const interval = setInterval(() => {
      tick++;
      const wave = Math.sin(tick * 0.4);

      setSnapshot((prev) => {
        const rawBytes = Math.round(14_680_000_000 + wave * 120_000_000);
        const rawQuota = prev.storage.rawPdfBucket.quotaBytes ?? 20_000_000_000;
        const rawPct = (rawBytes / rawQuota) * 100;
        const vmUsedGb = 48.2 + wave * 0.15;
        const vmPct = (vmUsedGb / prev.storage.vmHeadroom.totalGb) * 100;

        const maxPct = Math.max(rawPct, vmPct);
        const status = getPercentageStatus(maxPct);
        const globalStatus = status === 'critical' ? 'CRITICAL' : status === 'warning' ? 'WARNING' : 'HEALTHY';

        // Add subtle ping jitter to nodes
        const updatedNodes = prev.nodes.map((n) => {
          if (n.id === 'node-b') {
            return { ...n, pingMs: Math.max(10.5, 11.2 + wave * 1.2) };
          }
          if (n.id === 'node-c') {
            return { ...n, pingMs: Math.max(20.0, 21.8 + wave * 0.9) };
          }
          return n;
        });

        return {
          ...prev,
          timestamp: new Date().toLocaleTimeString(),
          globalStatus,
          storage: {
            ...prev.storage,
            rawPdfBucket: {
              ...prev.storage.rawPdfBucket,
              bytes: rawBytes,
              usagePct: rawPct,
            },
            vmHeadroom: {
              ...prev.storage.vmHeadroom,
              usedGb: vmUsedGb,
              availableGb: prev.storage.vmHeadroom.totalGb - vmUsedGb,
              usedPct: vmPct,
            },
          },
          nodes: updatedNodes,
        };
      });
    }, intervalMs);

    return () => clearInterval(interval);
  }, [intervalMs]);

  const purgeMockStorage = (tier: string) => {
    setSnapshot((prev) => {
      let updatedStorage = { ...prev.storage };

      if (tier === 'raw_pdfs' || tier === 'all') {
        updatedStorage.rawPdfBucket = {
          ...updatedStorage.rawPdfBucket,
          bytes: 0,
          usagePct: 0,
          objectCount: 0,
        };
      }
      if (tier === 'parquet' || tier === 'all') {
        updatedStorage.parquetLakeBucket = {
          ...updatedStorage.parquetLakeBucket,
          bytes: 0,
          usagePct: 0,
          tableCount: 0,
        };
      }
      if (tier === 'vectors' || tier === 'all') {
        const remainingBytes = 15_000_000;
        updatedStorage.pgvectorStore = {
          ...updatedStorage.pgvectorStore,
          embeddingsRows: 0,
          embeddingsBytes: 0,
          chunksRows: 0,
          chunksBytes: 0,
          indexesBytes: remainingBytes,
          totalBytes: remainingBytes,
          usagePct: (remainingBytes / (updatedStorage.pgvectorStore.quotaBytes ?? 5_000_000_000)) * 100,
        };
      }

      // Recalculate VM Headroom
      const newVmUsedGb = tier === 'all' ? 32.5 : Math.max(34.0, prev.storage.vmHeadroom.usedGb - 14.5);
      updatedStorage.vmHeadroom = {
        ...updatedStorage.vmHeadroom,
        usedGb: newVmUsedGb,
        availableGb: updatedStorage.vmHeadroom.totalGb - newVmUsedGb,
        usedPct: (newVmUsedGb / updatedStorage.vmHeadroom.totalGb) * 100,
      };

      return {
        ...prev,
        globalStatus: 'HEALTHY',
        storage: updatedStorage,
        activeWarningMessage: undefined,
      };
    });
  };

  return { snapshot, purgeMockStorage };
}
