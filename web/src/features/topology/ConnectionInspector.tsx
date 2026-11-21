import React from 'react';
import { TopologyConnection } from '../../types/topology.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Search, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';

export interface ConnectionInspectorProps {
  connection?: TopologyConnection;
}

export const ConnectionInspector: React.FC<ConnectionInspectorProps> = ({ connection }) => {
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
          Select a connection in the diagram or matrix to inspect diagnostics.
        </CardContent>
      </Card>
    );
  }

  const isDisconnected = connection.status === 'DISCONNECTED';
  const isDegraded = connection.status === 'DEGRADED';

  return (
    <Card className="h-full flex flex-col justify-between">
      <CardHeader>
        <CardTitle>
          <Search className="w-4 h-4 text-accent-blue" />
          <span>Connection Inspector</span>
        </CardTitle>
        {connection.note && (
          <Badge variant={isDisconnected ? 'critical' : 'info'} size="sm">
            {connection.note}
          </Badge>
        )}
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
          <span className="text-text-muted">Status:</span>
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
              {connection.status === 'CONNECTED'
                ? 'Connected'
                : connection.status === 'DISCONNECTED'
                ? 'Disconnected'
                : 'Degraded'}
            </span>
          </div>
        </div>

        {/* RTT Ping */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">RTT:</span>
          <span
            className={`font-bold tabular-nums ${
              connection.latencyMs !== undefined ? 'text-accent-green' : 'text-accent-red'
            }`}
          >
            {connection.latencyMs !== undefined ? `${connection.latencyMs} ms` : '—'}
          </span>
        </div>

        {/* Last Heartbeat */}
        <div className="flex items-center justify-between pb-2 border-b border-border-subtle/40">
          <span className="text-text-muted">Last Heartbeat:</span>
          <span className="text-text-secondary">{connection.lastHeartbeat}</span>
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
              <ShieldAlert className="w-3.5 h-3.5 text-accent-red" />
            ) : (
              <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
            )}
            <span>{isDisconnected ? 'Diagnostic Alert' : 'Link Description'}</span>
          </div>
          {connection.details || 'Standard inter-process communication.'}
        </div>
      </CardContent>
    </Card>
  );
};
