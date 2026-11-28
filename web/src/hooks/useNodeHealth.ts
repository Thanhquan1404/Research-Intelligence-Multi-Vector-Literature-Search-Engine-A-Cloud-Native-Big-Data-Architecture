/**
 * Custom React hook for live Node Health and Mesh Latency matrix polling.
 * Enforces Zero-Fallback Policy: on error or failure, transitions to OFFLINE
 * without injecting synthetic mock records.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { NodeHealthDetail, MeshLatencyMatrixData } from '../types/nodeHealth.types';
import { nodeHealthApiClient } from '../api/nodeHealthApiClient';

export type NodeConnectionStatus = 'CONNECTING' | 'CONNECTED' | 'DEGRADED' | 'OFFLINE';

export interface UseNodeHealthReturn {
  nodes: NodeHealthDetail[];
  meshMatrix: MeshLatencyMatrixData | null;
  connectionStatus: NodeConnectionStatus;
  isApiConnected: boolean;
  lastSyncedAt: string | null;
  refresh: () => Promise<void>;
  isInitialLoading: boolean;
  isFetching: boolean;
  errorMessage: string | null;
}

export function useNodeHealth(pollIntervalMs: number = 3000): UseNodeHealthReturn {
  const [nodes, setNodes] = useState<NodeHealthDetail[]>([]);
  const [meshMatrix, setMeshMatrix] = useState<MeshLatencyMatrixData | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<NodeConnectionStatus>('CONNECTING');
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(true);
  const [isFetching, setIsFetching] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const isMountedRef = useRef<boolean>(true);

  const fetchNodeHealthData = useCallback(async () => {
    setIsFetching(true);
    try {
      const [healthRes, meshRes] = await Promise.all([
        nodeHealthApiClient.getNodeHealthOverview(),
        nodeHealthApiClient.getMeshLatencyMatrix(),
      ]);

      if (!isMountedRef.current) return;

      setNodes(healthRes.nodes);
      setMeshMatrix(meshRes);

      // Determine operational status
      const offlineCount = healthRes.nodes.filter((n) => n.status === 'OFFLINE').length;
      if (offlineCount === 0) {
        setConnectionStatus('CONNECTED');
      } else if (offlineCount < healthRes.nodes.length) {
        setConnectionStatus('DEGRADED');
      } else {
        setConnectionStatus('OFFLINE');
      }

      setLastSyncedAt(new Date().toLocaleTimeString());
      setErrorMessage(null);
    } catch (err: unknown) {
      if (!isMountedRef.current) return;

      const msg = err instanceof Error ? err.message : 'Failed to reach Node Health API';
      setConnectionStatus('OFFLINE');
      setNodes([]);
      setMeshMatrix(null);
      setErrorMessage(msg);
      // Zero-fallback: strictly do not load or retain stale mock/offline data
    } finally {
      if (isMountedRef.current) {
        setIsInitialLoading(false);
        setIsFetching(false);
      }
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    fetchNodeHealthData();

    if (pollIntervalMs > 0) {
      const intervalId = setInterval(fetchNodeHealthData, pollIntervalMs);
      return () => {
        isMountedRef.current = false;
        clearInterval(intervalId);
      };
    }

    return () => {
      isMountedRef.current = false;
    };
  }, [fetchNodeHealthData, pollIntervalMs]);

  const isApiConnected = errorMessage === null && nodes.length > 0;

  return {
    nodes,
    meshMatrix,
    connectionStatus,
    isApiConnected,
    lastSyncedAt,
    refresh: fetchNodeHealthData,
    isInitialLoading,
    isFetching,
    errorMessage,
  };
}
