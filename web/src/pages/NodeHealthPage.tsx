import React, { useState, useEffect } from 'react';
import { useNodeHealth } from '../hooks/useNodeHealth';
import { NodeTopologyCard } from '../features/node-health/NodeTopologyCard';
import { MeshLatencyMatrix } from '../features/node-health/MeshLatencyMatrix';
import { Badge } from '../components/ui/Badge';
import { RefreshCw, AlertTriangle, X, AlertCircle } from 'lucide-react';

export const NodeHealthPage: React.FC = () => {
  const {
    nodes,
    meshMatrix,
    connectionStatus,
    lastSyncedAt,
    refresh,
    isInitialLoading,
    isFetching,
    errorMessage,
  } = useNodeHealth(3000);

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

  return (
    <div className="space-y-6 relative">
      {/* Top-Right Error Notification Window */}
      {showErrorToast && errorMessage && (
        <div className="fixed top-5 right-5 z-50 max-w-sm sm:max-w-md w-full animate-in fade-in slide-in-from-top-4 duration-300">
          <div className="bg-surface-card/95 backdrop-blur-md border border-accent-red/50 shadow-2xl rounded-xl p-4 flex items-start gap-3 text-xs">
            <AlertCircle className="w-5 h-5 text-accent-red shrink-0 mt-0.5" />
            <div className="flex-1 space-y-1">
              <div className="font-bold text-text-primary text-sm flex items-center justify-between">
                <span>Node Telemetry Error</span>
                <span className="text-[10px] text-accent-red font-mono uppercase tracking-wider">Offline</span>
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
              className="text-text-muted hover:text-text-primary p-1 rounded-md transition-colors"
              title="Close notification"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Page Title & Connection Status */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">
            Distributed Node Health & Mesh Connectivity
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Live WireGuard connection status, service availability, and roundtrip network latency across compute hosts.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Badge
            variant={
              connectionStatus === 'CONNECTED'
                ? 'normal'
                : connectionStatus === 'DEGRADED'
                ? 'warning'
                : 'critical'
            }
            size="sm"
          >
            <span className="flex items-center gap-1.5 font-mono">
              <span
                className={`w-2 h-2 rounded-full ${
                  connectionStatus === 'CONNECTED'
                    ? 'bg-accent-green animate-pulse'
                    : connectionStatus === 'DEGRADED'
                    ? 'bg-accent-amber'
                    : 'bg-accent-red'
                }`}
              />
              {connectionStatus === 'CONNECTED'
                ? 'API Connected'
                : connectionStatus === 'DEGRADED'
                ? 'Degraded Nodes'
                : 'Offline / Zero Fallback'}
            </span>
          </Badge>

          {lastSyncedAt && (
            <span className="text-[11px] text-text-muted font-mono hidden md:inline">
              Synced: {lastSyncedAt}
            </span>
          )}

          {/* Interactive Loading / Refresh Button */}
          {/* <button
            onClick={() => refresh()}
            disabled={isFetching}
            className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-mono transition-colors border ${
              isFetching
                ? 'bg-surface-elevated/80 text-accent-blue border-accent-blue/40 cursor-wait'
                : 'bg-surface-card hover:bg-surface-elevated text-text-muted hover:text-text-primary border-border-subtle/50'
            }`}
            title="Refresh cluster node telemetry"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin text-accent-blue' : ''}`} />
            <span>{isFetching ? 'Fetching...' : 'Refresh'}</span>
          </button> */}
        </div>
      </div>

      {/* 3 Large Node Cards Grid */}
      {isInitialLoading && nodes.length === 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-64 rounded-xl bg-surface-card border border-border-subtle/40 animate-pulse p-6 flex flex-col justify-between"
            >
              <div className="space-y-3">
                <div className="h-4 bg-surface-elevated rounded w-1/2" />
                <div className="h-3 bg-surface-elevated rounded w-3/4" />
              </div>
              <div className="h-8 bg-surface-elevated rounded" />
            </div>
          ))}
        </div>
      ) : nodes.length === 0 ? (
        <div className="p-12 text-center rounded-xl bg-surface-card border border-border-subtle/40 text-text-muted space-y-2">
          <AlertTriangle className="w-8 h-8 text-accent-amber mx-auto" />
          <div className="font-semibold text-text-primary">No Node Telemetry Available</div>
          <p className="text-xs">
            The cluster nodes could not be discovered or the API server is currently unreachable.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {nodes.map((node) => (
            <NodeTopologyCard key={node.id} node={node} />
          ))}
        </div>
      )}

      {/* Mesh Latency Table */}
      <MeshLatencyMatrix matrix={meshMatrix} />
    </div>
  );
};
