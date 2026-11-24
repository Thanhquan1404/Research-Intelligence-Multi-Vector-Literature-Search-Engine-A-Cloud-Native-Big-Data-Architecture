import React, { useState, useEffect } from 'react';
import { useSystemTopology } from '../hooks/useSystemTopology';
import { TopologyDiagram } from '../features/topology/TopologyDiagram';
import { LiveConnectionMatrix } from '../features/topology/LiveConnectionMatrix';
import { ConnectionInspector } from '../features/topology/ConnectionInspector';
import { RefreshCw, AlertCircle, X } from 'lucide-react';

export interface SystemTopologyPageProps {
  onNavigateToStorage?: () => void;
  lastUpdated?: string;
}

export const SystemTopologyPage: React.FC<SystemTopologyPageProps> = ({
  lastUpdated: propLastUpdated,
}) => {
  const {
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
  } = useSystemTopology();

  // Top-right floating error toast state
  const [showErrorToast, setShowErrorToast] = useState<boolean>(false);

  useEffect(() => {
    if (errorMessage) {
      setShowErrorToast(true);
      const timer = setTimeout(() => {
        setShowErrorToast(false);
      }, 8000); // 8-second auto dismiss
      return () => clearTimeout(timer);
    } else {
      setShowErrorToast(false);
    }
  }, [errorMessage]);

  const selectedConnection =
    connections.find((c) => c.id === selectedConnectionId) || connections[0];

  return (
    <div className="space-y-6 relative">
      {/* Top-Right Error Notification Window */}
      {showErrorToast && errorMessage && (
        <div className="fixed top-5 right-5 z-50 max-w-sm sm:max-w-md w-full animate-in fade-in slide-in-from-top-4 duration-300">
          <div className="bg-surface-card/95 backdrop-blur-md border border-accent-red/50 shadow-2xl rounded-xl p-4 flex items-start gap-3 text-xs">
            <AlertCircle className="w-5 h-5 text-accent-red shrink-0 mt-0.5" />
            <div className="flex-1 space-y-1">
              <div className="font-bold text-text-primary text-sm flex items-center justify-between">
                <span>Topology Telemetry Error</span>
                <span className="text-[10px] text-accent-red font-mono uppercase tracking-wider">
                  Network Failure
                </span>
              </div>
              <p className="text-text-secondary leading-relaxed font-mono text-[11px] break-words">
                {errorMessage}
              </p>
              <div className="pt-2 flex items-center gap-2">
                <button
                  onClick={() => refresh()}
                  className="px-2.5 py-1 rounded-md bg-accent-red/20 text-accent-red hover:bg-accent-red/30 font-medium transition-colors"
                >
                  Retry Fetch
                </button>
                <button
                  onClick={() => setShowErrorToast(false)}
                  className="px-2 py-1 rounded-md hover:bg-surface-elevated text-text-muted hover:text-text-primary transition-colors"
                >
                  Dismiss
                </button>
              </div>
            </div>
            <button
              onClick={() => setShowErrorToast(false)}
              className="text-text-muted hover:text-text-primary p-0.5"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Page Title & Context Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">
            System Topology & Service Connectivity
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Live WireGuard connection matrix, inter-service protocol mesh, and dynamic TCP/HTTP heartbeat diagnostics.
          </p>
        </div>

        {/* Global Manual Refresh Button */}
        <div className="flex items-center gap-3">
          {/* <button
            onClick={() => refresh()}
            disabled={isFetching}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-border-subtle/80 bg-surface-elevated/40 hover:bg-surface-elevated text-xs font-mono text-text-primary transition-all disabled:opacity-50"
            title="Trigger instant telemetry refresh"
          >
            <RefreshCw
              className={`w-3.5 h-3.5 text-accent-blue ${
                isFetching ? 'animate-spin' : ''
              }`}
            />
            <span>{isFetching ? 'Refreshing...' : 'Refresh'}</span>
          </button> */}
        </div>
      </div>

      {/* Main Dynamic Topology Diagram */}
      <TopologyDiagram
        connections={connections}
        selectedConnectionId={selectedConnectionId}
        onSelectConnection={setSelectedConnectionId}
      />

      {/* Connection Legend & Global Status Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 px-4 py-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 text-xs font-mono">
        <div className="flex items-center gap-5">
          <div className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-green" />
            <span>Connected ({summary?.connected_count ?? 0})</span>
          </div>
          <div className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-yellow" />
            <span>Degraded ({summary?.degraded_count ?? 0})</span>
          </div>
          <div className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-red animate-pulse" />
            <span>Disconnected ({summary?.disconnected_count ?? 0})</span>
          </div>
        </div>

        <div className="flex items-center gap-4 text-text-muted text-[11px]">
          <span>
            Last Updated:{' '}
            {lastSyncedAt || propLastUpdated || (isInitialLoading ? 'Connecting...' : '—')}
          </span>
          <span className="text-border-subtle">|</span>
          <span>
            Global Latency:{' '}
            <strong className="text-accent-green font-bold">
              {summary?.global_avg_latency_ms !== null &&
              summary?.global_avg_latency_ms !== undefined
                ? `${summary.global_avg_latency_ms} ms`
                : '—'}
            </strong>
          </span>
        </div>
      </div>

      {/* Bottom Dual-Panel: Live Connection Matrix + Connection Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-stretch">
        <div className="xl:col-span-8">
          <LiveConnectionMatrix
            connections={connections}
            selectedConnectionId={selectedConnectionId}
            onSelectConnection={setSelectedConnectionId}
          />
        </div>
        <div className="xl:col-span-4">
          <ConnectionInspector
            connection={selectedConnection}
            detail={inspectorDetail}
            isLoading={isDetailLoading}
          />
        </div>
      </div>
    </div>
  );
};
