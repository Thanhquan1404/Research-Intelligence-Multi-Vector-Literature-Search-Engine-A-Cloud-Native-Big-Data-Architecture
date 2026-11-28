/**
 * Custom React hook for live Data Ingestion Management telemetry and controls.
 * Enforces strict Zero-Fallback Policy: on network or backend failure, transitions
 * to OFFLINE and clears stale state without ever injecting mock records.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  ingestionWorkerApiClient,
  WorkerApiContractError,
} from '../api/ingestionWorkerApiClient';
import {
  WorkerCommandResponse,
  WorkerConnectionStatus,
  WorkerCycleRun,
  WorkerExecutionSettings,
  WorkerOverviewData,
  WorkerSettingsUpdatePayload,
  WorkerStatusSnapshot,
  WorkerTimeWindow,
} from '../types/ingestionWorker.types';

export interface UseIngestionWorkerReturn {
  status: WorkerStatusSnapshot | null;
  overview: WorkerOverviewData | null;
  runs: WorkerCycleRun[];
  settings: WorkerExecutionSettings | null;
  connectionStatus: WorkerConnectionStatus;
  lastSyncedAt: string | null;
  isInitialLoading: boolean;
  isFetching: boolean;
  errorMessage: string | null;
  refresh: () => Promise<void>;
  applySettings: (payload: WorkerSettingsUpdatePayload) => Promise<WorkerExecutionSettings>;
  resetSettingsToEnv: () => Promise<WorkerExecutionSettings>;
  triggerRunNow: () => Promise<WorkerCommandResponse>;
  pauseWorker: () => Promise<WorkerCommandResponse>;
  resumeWorker: () => Promise<WorkerCommandResponse>;
}

export function useIngestionWorker(
  timeWindow: WorkerTimeWindow = '24h',
  pollIntervalMs: number = 5000
): UseIngestionWorkerReturn {
  const [status, setStatus] = useState<WorkerStatusSnapshot | null>(null);
  const [overview, setOverview] = useState<WorkerOverviewData | null>(null);
  const [runs, setRuns] = useState<WorkerCycleRun[]>([]);
  const [settings, setSettings] = useState<WorkerExecutionSettings | null>(null);
  const [connectionStatus, setConnectionStatus] =
    useState<WorkerConnectionStatus>('CONNECTING');
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);
  const [isFetching, setIsFetching] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const isMountedRef = useRef<boolean>(true);
  const settingsLoadedRef = useRef<boolean>(false);

  const fetchAll = useCallback(async () => {
    setIsFetching(true);
    try {
      const [liveStatus, liveOverview, liveRuns, liveSettings] = await Promise.all([
        ingestionWorkerApiClient.getStatus(),
        ingestionWorkerApiClient.getOverview(timeWindow),
        ingestionWorkerApiClient.getRecentRuns(15),
        settingsLoadedRef.current
          ? Promise.resolve(null)
          : ingestionWorkerApiClient.getSettings(),
      ]);

      if (!isMountedRef.current) return;

      setStatus(liveStatus);
      setOverview(liveOverview);
      setRuns(liveRuns);
      if (liveSettings !== null) {
        setSettings(liveSettings);
        settingsLoadedRef.current = true;
      }

      if (!liveStatus.runtime.workerOnline || !liveStatus.readiness.isReady) {
        setConnectionStatus('DEGRADED');
      } else {
        setConnectionStatus('CONNECTED');
      }

      setLastSyncedAt(new Date().toLocaleTimeString('en-US', { hour12: false }));
      setErrorMessage(null);
    } catch (err: unknown) {
      if (!isMountedRef.current) return;

      const msg =
        err instanceof WorkerApiContractError || err instanceof Error
          ? err.message
          : 'Failed to reach Data Ingestion Worker API (/api/v1/worker/*)';

      // Zero-Fallback Policy: never inject mock data on offline failure
      settingsLoadedRef.current = false;
      setConnectionStatus('OFFLINE');
      setStatus(null);
      setOverview(null);
      setRuns([]);
      setSettings(null);
      setErrorMessage(msg);
    } finally {
      if (isMountedRef.current) {
        setIsInitialLoading(false);
        setIsFetching(false);
      }
    }
  }, [timeWindow]);

  useEffect(() => {
    isMountedRef.current = true;
    fetchAll();

    if (pollIntervalMs > 0) {
      const id = setInterval(fetchAll, pollIntervalMs);
      return () => {
        isMountedRef.current = false;
        clearInterval(id);
      };
    }

    return () => {
      isMountedRef.current = false;
    };
  }, [fetchAll, pollIntervalMs]);

  const applySettings = useCallback(
    async (payload: WorkerSettingsUpdatePayload): Promise<WorkerExecutionSettings> => {
      const updated = await ingestionWorkerApiClient.updateSettings(payload);
      if (isMountedRef.current) {
        setSettings(updated);
      }
      return updated;
    },
    []
  );

  const resetSettingsToEnv = useCallback(async (): Promise<WorkerExecutionSettings> => {
    const reset = await ingestionWorkerApiClient.resetSettingsToEnv();
    if (isMountedRef.current) {
      setSettings(reset);
    }
    return reset;
  }, []);

  const triggerRunNow = useCallback(async (): Promise<WorkerCommandResponse> => {
    const res = await ingestionWorkerApiClient.triggerRun(
      settings?.paperLimit,
      settings?.categories
    );
    await fetchAll();
    return res;
  }, [fetchAll, settings]);

  const pauseWorker = useCallback(async (): Promise<WorkerCommandResponse> => {
    const res = await ingestionWorkerApiClient.pauseWorker();
    await fetchAll();
    return res;
  }, [fetchAll]);

  const resumeWorker = useCallback(async (): Promise<WorkerCommandResponse> => {
    const res = await ingestionWorkerApiClient.resumeWorker();
    await fetchAll();
    return res;
  }, [fetchAll]);

  return {
    status,
    overview,
    runs,
    settings,
    connectionStatus,
    lastSyncedAt,
    isInitialLoading,
    isFetching,
    errorMessage,
    refresh: fetchAll,
    applySettings,
    resetSettingsToEnv,
    triggerRunNow,
    pauseWorker,
    resumeWorker,
  };
}
