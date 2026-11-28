import React from 'react';
import { TopologyConnection, ConnectionInspectorDetailData } from '../../types/topology.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Search, ShieldAlert, CheckCircle2, Loader2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';

export interface ConnectionInspectorProps {
  connection?: TopologyConnection;
  detail?: ConnectionInspectorDetailData | null;
  isLoading?: boolean;
}

export const ConnectionInspector: React.FC<ConnectionInspectorProps> = ({
  connection,
  detail,
  isLoading = false,
}) => {
  if (!connection) {
    return (
      <Card className="h-full">
        <CardHeader>
          <CardTitle>
            <Search className="w-4 h-4 text-accent-blue" />
            <span>Connection Inspector</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="flex items-center justify-center p-8 text-xs text-text-muted">
          Select a connection row in the matrix to inspect deep telemetry.
        </CardContent>
      </Card>
    );
  }

  const isDisconnected = (detail?.status || connection.status) === 'DISCONNECTED';
  const isDegraded = (detail?.status || connection.status) === 'DEGRADED';
  const displayLatency = detail?.latency_ms ?? connection.latencyMs;

  return (
    <Card className="h-full flex flex-col justify-between">
      <CardHeader>
        <div className="flex items-center justify-between w-full">
          <CardTitle>
            <Search className="w-4 h-4 text-accent-blue" />
            <span>Connection Inspector</span>
            {isLoading && <Loader2 className="w-3.5 h-3.5 text-accent-blue animate-spin ml-1.5" />}
          </CardTitle>
          <Badge
            variant={
              isDisconnected
                ? 'critical'
                : isDegraded
                ? 'warning'
                : 'normal'
            }
            size="sm"
          >
            {isDisconnected ? 'CRITICAL' : isDegraded ? 'DEGRADED' : 'HEALTHY'}
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-3.5 text-xs font-mono">
        {/* Source */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Source:</span>
          <span className="text-text-primary font-bold">{connection.sourceHost}</span>
        </div>

        {/* Destination */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Destination:</span>
          <span className="text-accent-teal font-bold">{connection.destinationHost}</span>
        </div>

        {/* Protocol & Port */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Protocol:</span>
          <span className="text-text-secondary">
            {connection.protocol} {connection.port ? `:${connection.port}` : ''}
          </span>
        </div>

        {/* Live Status */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Live Status:</span>
          <div className="flex items-center gap-1.5 font-bold">
            <span
              className={`w-2 h-2 rounded-full ${
                isDisconnected
                  ? 'bg-accent-red animate-pulse'
                  : isDegraded
                  ? 'bg-accent-yellow'
                  : 'bg-accent-green'
              }`}
            />
            <span
              className={
                isDisconnected
                  ? 'text-accent-red'
                  : isDegraded
                  ? 'text-accent-yellow'
                  : 'text-accent-green'
              }
            >
              {isDisconnected
                ? 'Disconnected'
                : isDegraded
                ? 'Degraded'
                : 'Connected'}
            </span>
          </div>
        </div>

        {/* RTT Ping */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">RTT Latency:</span>
          <span
            className={`font-bold tabular-nums ${
              displayLatency !== undefined && displayLatency !== null
                ? 'text-accent-green'
                : 'text-accent-red'
            }`}
          >
            {displayLatency !== undefined && displayLatency !== null
              ? `${displayLatency} ms`
              : '—'}
          </span>
        </div>

        {/* Jitter */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Jitter:</span>
          <span className="text-text-primary font-bold">
            {detail?.jitter_ms !== undefined && detail?.jitter_ms !== null
              ? `±${detail.jitter_ms} ms`
              : '—'}
          </span>
        </div>

        {/* Packet Loss */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Packet Loss:</span>
          <span
            className={`font-bold ${
              (detail?.packet_loss_pct ?? 0) > 0 ? 'text-accent-red' : 'text-accent-green'
            }`}
          >
            {detail ? `${detail.packet_loss_pct}%` : isDisconnected ? '100.0%' : '0.0%'}
          </span>
        </div>

        {/* Last Successful Handshake */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Handshake:</span>
          <span className="text-text-secondary text-[11px] truncate max-w-[190px]">
            {detail?.last_successful_handshake || connection.lastHeartbeat}
          </span>
        </div>

        {/* Probe Method */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Probe Method:</span>
          <span className="text-accent-blue">{connection.probeMethod}</span>
        </div>

        {/* Context Note / Diagnostic Banner */}
        <div
          className={`p-2.5 rounded-lg border text-[11px] leading-relaxed ${
            isDisconnected
              ? 'bg-accent-red/10 border-accent-red/40 text-accent-red'
              : 'bg-surface-elevated/50 border-border-subtle/60 text-text-muted'
          }`}
        >
          <div className="flex items-center gap-1.5 font-bold mb-0.5">
            {isDisconnected ? (
              <ShieldAlert className="w-3.5 h-3.5 text-accent-red shrink-0" />
            ) : (
              <CheckCircle2 className="w-3.5 h-3.5 text-accent-green shrink-0" />
            )}
            <span>{isDisconnected ? 'Diagnostic Alert' : 'Link Description'}</span>
          </div>
          <div>
            {isDisconnected
              ? detail?.error_detail || 'Connection refused or timed out.'
              : connection.details || 'Standard inter-process communication.'}
          </div>
          {detail?.telemetry_metrics?.wireguard_endpoint && (
            <div className="mt-1 pt-1 border-t border-border-subtle/40 text-[10px] text-text-muted font-mono">
              Endpoint: {detail.telemetry_metrics.wireguard_endpoint}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};
