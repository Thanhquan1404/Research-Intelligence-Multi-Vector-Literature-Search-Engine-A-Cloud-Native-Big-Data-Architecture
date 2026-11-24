import React from 'react';
import { NodeHealthDetail } from '../types/nodeHealth.types';
import { useNodeHealth } from '../hooks/useNodeHealth';
import { NodeTopologyCard } from '../features/node-health/NodeTopologyCard';
import { MeshLatencyMatrix } from '../features/node-health/MeshLatencyMatrix';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Activity, ShieldCheck, Zap, RefreshCw, AlertTriangle } from 'lucide-react';

export interface NodeHealthPageProps {
  nodes?: NodeHealthDetail[];
}

export const NodeHealthPage: React.FC<NodeHealthPageProps> = ({ nodes: propNodes }) => {
  const {
    nodes: liveNodes,
    meshMatrix,
    connectionStatus,
    lastSyncedAt,
    refresh,
    isInitialLoading,
    errorMessage,
  } = useNodeHealth(3000);

  // If parent passed explicit nodes, use them; otherwise use live telemetry hook
  const nodes = propNodes && propNodes.length > 0 ? propNodes : liveNodes;

  return (
    <div className="space-y-6">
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

          <button
            onClick={() => refresh()}
            className="p-1.5 rounded-md hover:bg-surface-elevated/60 text-text-muted hover:text-text-primary transition-colors border border-border-subtle/50"
            title="Force refresh telemetry"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Offline Error Alert (Enforces Zero-Fallback Policy) */}
      {connectionStatus === 'OFFLINE' && errorMessage && (
        <div className="p-3.5 rounded-lg bg-accent-red/10 border border-accent-red/30 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2 text-accent-red">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>
              <strong>Zero-Fallback Gate Active:</strong> Telemetry API unreachable ({errorMessage}).
              Synthetic mock fallback data is strictly prohibited and disabled.
            </span>
          </div>
          <button
            onClick={() => refresh()}
            className="px-2.5 py-1 rounded bg-accent-red/20 text-accent-red font-semibold hover:bg-accent-red/30 transition-colors"
          >
            Retry Connection
          </button>
        </div>
      )}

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
            The cluster nodes could not be discovered or the API server is offline.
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

      {/* Network SLA & Overload Policy Card */}
      <Card>
        <CardHeader>
          <CardTitle>
            <ShieldCheck className="w-4 h-4 text-accent-green" />
            <span>Gateway Ingress & Overload Protection Policies</span>
          </CardTitle>
          <span className="text-xs text-accent-green font-mono">
            Active Nginx Policy: 5r/s • burst 10 nodelay
          </span>
        </CardHeader>
        <CardContent className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
          <div className="p-3.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-1">
            <span className="text-text-muted flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-accent-blue" />
              Rate Limit Threshold
            </span>
            <span className="text-text-primary font-bold text-sm">5 Requests / Sec</span>
            <p className="text-[11px] text-text-muted">Overload returns HTTP 503 instantly to protect single-worker search engine.</p>
          </div>

          <div className="p-3.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-1">
            <span className="text-text-muted flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-accent-teal" />
              PgBouncer Pool Mode
            </span>
            <span className="text-text-primary font-bold text-sm">Transaction Pool (:6432)</span>
            <p className="text-[11px] text-text-muted">Safeguards PostgreSQL 17 from connection exhaustion during parallel PySpark ingestion.</p>
          </div>

          <div className="p-3.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-1">
            <span className="text-text-muted flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-accent-purple" />
              SPECTER2 TCP Auth
            </span>
            <span className="text-text-primary font-bold text-sm">SPECTER_API_KEY Gate</span>
            <p className="text-[11px] text-text-muted">Rejects unauthorized TCP requests from other WireGuard network peers.</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
