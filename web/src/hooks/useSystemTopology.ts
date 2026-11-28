/**
 * Custom React hook for live System Topology connections and inspector polling.
 * Enforces Zero-Fallback Policy: on error or network failure, displays error state
 * without substituting synthetic mock records.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  TopologyConnection,
  TopologySummaryData,
  ConnectionInspectorDetailData,
} from '../types/topology.types';
import { TOPOLOGY_CONNECTIONS_METADATA } from '../config/topologyMetadata';
import { topologyApiClient } from '../api/topologyApiClient';

export interface UseSystemTopologyReturn {
  connections: TopologyConnection[];
  summary: TopologySummaryData | null;
  inspectorDetail: ConnectionInspectorDetailData | null;
  selectedConnectionId: string;
  setSelectedConnectionId: (id: string) => void;
  isInitialLoading: boolean;
  isFetching: boolean;
  isDetailLoading: boolean;
  errorMessage: string | null;
  lastSyncedAt: string | null;
  refresh: () => Promise<void>;
}

export function useSystemTopology(
  customIntervalMs?: number
): UseSystemTopologyReturn {
  // Read re-fetch speed from Vite env variable or custom override (default 3000ms)
  const pollIntervalMs =
    customIntervalMs ||
    Number((import.meta as unknown as { env?: Record<string, string> }).env?.VITE_TOPOLOGY_POLL_INTERVAL_MS) ||
    3000;

  const [connections, setConnections] = useState<TopologyConnection[]>([]);
  const [summary, setSummary] = useState<TopologySummaryData | null>(null);
  const [selectedConnectionId, setSelectedConnectionId] = useState<string>('conn-7');
  const [inspectorDetail, setInspectorDetail] =
    useState<ConnectionInspectorDetailData | null>(null);

  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);
  const [isFetching, setIsFetching] = useState<boolean>(false);
  const [isDetailLoading, setIsDetailLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);

  const isMountedRef = useRef<boolean>(true);

  // Fetch Section 1: Overview connections
  const fetchOverview = useCallback(async (): Promise<void> => {
    setIsFetching(true);
    try {
      const data = await topologyApiClient.getTopologyOverview();
      if (!isMountedRef.current) return;

      const liveMap = new Map(data.connections.map((c) => [c.id, c]));

      // Merge dynamic telemetry with static metadata per Rule 8
      const merged: TopologyConnection[] = TOPOLOGY_CONNECTIONS_METADATA.map(
        (meta) => {
          const live = liveMap.get(meta.id);
          return {
            ...meta,
            status: live ? live.status : 'DISCONNECTED',
            latencyMs:
              live?.latency_ms !== null && live?.latency_ms !== undefined
                ? live.latency_ms
                : undefined,
            lastHeartbeat: live
              ? new Date(live.last_heartbeat).toLocaleTimeString()
              : '—',
          };
        }
      );

      setConnections(merged);
      setSummary(data.summary);
      setLastSyncedAt(new Date().toLocaleTimeString());
      setErrorMessage(null);
    } catch (err: unknown) {
      if (!isMountedRef.current) return;
      const msg =
        err instanceof Error
          ? err.message
          : 'Unable to connect to topology telemetry service.';
      setConnections([]);
      setSummary(null);
      setInspectorDetail(null);
      setErrorMessage(msg);
    } finally {
      if (isMountedRef.current) {
        setIsFetching(false);
        setIsInitialLoading(false);
      }
    }
  }, []);

  // Fetch Section 2: Inspector detail for selected connection
  const fetchInspectorDetail = useCallback(
    async (connId: string): Promise<void> => {
      setIsDetailLoading(true);
      try {
        const detail = await topologyApiClient.getConnectionInspectorDetail(connId);
        if (!isMountedRef.current) return;
        setInspectorDetail(detail);
      } catch (err: unknown) {
        if (!isMountedRef.current) return;
        // Keep existing detail or set error state without breaking whole page
        loggerError(err);
      } finally {
        if (isMountedRef.current) {
          setIsDetailLoading(false);
        }
      }
    },
    []
  );

  const loggerError = (err: unknown) => {
    console.warn('[useSystemTopology] Inspector fetch error:', err);
  };

  // Full manual refresh
  const refresh = useCallback(async (): Promise<void> => {
    await Promise.all([
      fetchOverview(),
      fetchInspectorDetail(selectedConnectionId),
    ]);
  }, [fetchOverview, fetchInspectorDetail, selectedConnectionId]);

  // Initial fetch and polling loop
  useEffect(() => {
    isMountedRef.current = true;
    fetchOverview();
    fetchInspectorDetail(selectedConnectionId);

    const intervalId = window.setInterval(() => {
      fetchOverview();
      fetchInspectorDetail(selectedConnectionId);
    }, pollIntervalMs);

    return () => {
      isMountedRef.current = false;
      window.clearInterval(intervalId);
    };
  }, [fetchOverview, fetchInspectorDetail, pollIntervalMs, selectedConnectionId]);

  return {
    connections,
    summary,
    inspectorDetail,
    selectedConnectionId,
    setSelectedConnectionId,
    isInitialLoading,
    isFetching,
    isDetailLoading,
    errorMessage,
    lastSyncedAt,
    refresh,
  };
}
