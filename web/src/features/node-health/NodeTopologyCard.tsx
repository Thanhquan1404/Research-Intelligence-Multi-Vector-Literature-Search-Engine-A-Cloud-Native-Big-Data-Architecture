import React from 'react';
import { NodeHealthDetail } from '../../types/nodeHealth.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Server, Activity, Cpu, HardDrive } from 'lucide-react';
import { formatLatency } from '../../utils/formatLatency';
import { Badge } from '../../components/ui/Badge';

export interface NodeTopologyCardProps {
  node: NodeHealthDetail;
}

export const NodeTopologyCard: React.FC<NodeTopologyCardProps> = ({ node }) => {
  const isHealthy = node.status === 'HEALTHY';
  const isDegraded = node.status === 'DEGRADED';

  return (
    <Card className="flex flex-col justify-between">
      <CardHeader>
        <CardTitle>
          <Server className="w-4 h-4 text-accent-blue" />
          <span>{node.name}</span>
        </CardTitle>
        <Badge
          variant={isHealthy ? 'normal' : isDegraded ? 'warning' : 'critical'}
          size="sm"
        >
          {node.status}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Host, OS, Role */}
        <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-1.5 text-xs">
          <div className="flex justify-between">
            <span className="text-text-muted">Host IP:</span>
            <span className="font-mono font-medium text-text-primary">{node.host}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-text-muted">Role:</span>
            <span className="text-text-secondary">{node.role}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-text-muted">OS / Arch:</span>
            <span className="text-text-secondary">{node.os || '—'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-text-muted">Hardware:</span>
            <span className="text-text-secondary truncate max-w-[210px]" title={node.hardware || ''}>
              {node.hardware || '—'}
            </span>
          </div>
        </div>

        {/* Live Network Latency */}
        <div className="flex items-center justify-between p-3 rounded-lg bg-black/20 border border-border-subtle/40">
          <div className="flex items-center gap-2 text-xs text-text-secondary">
            <Activity className="w-4 h-4 text-accent-teal" />
            <span>Tailscale WireGuard Ping</span>
          </div>
          <span
            className={`font-mono font-bold tabular-nums text-sm ${
              node.pingMs !== null ? 'text-accent-teal' : 'text-accent-red'
            }`}
          >
            {node.pingMs !== null ? formatLatency(node.pingMs) : 'Offline / Unreachable'}
          </span>
        </div>

        {/* Host Telemetry & Zero-Fallback Metrics */}
        <div className="p-3 rounded-lg bg-surface-elevated/20 border border-border-subtle/40 space-y-2">
          <div className="flex items-center justify-between text-[11px] font-semibold text-text-muted uppercase tracking-wider">
            <span>Machine Host Metrics</span>
            <span className="text-[10px] text-text-muted/70 font-normal lowercase">(Zero-Fallback Live)</span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs font-mono">
            <div className="p-2 rounded bg-black/20 border border-border-subtle/30 space-y-0.5">
              <span className="text-[10px] text-text-muted flex items-center gap-1">
                <Cpu className="w-3 h-3 text-accent-blue" />
                CPU Load
              </span>
              <div className="font-bold text-text-primary">
                {node.metrics?.cpuPct !== null && node.metrics?.cpuPct !== undefined
                  ? `${node.metrics.cpuPct}%`
                  : <span className="text-text-muted/60 text-[11px]">Unmeasured</span>}
              </div>
            </div>

            <div className="p-2 rounded bg-black/20 border border-border-subtle/30 space-y-0.5">
              <span className="text-[10px] text-text-muted flex items-center gap-1">
                <HardDrive className="w-3 h-3 text-accent-purple" />
                Host RAM
              </span>
              <div className="font-bold text-text-primary">
                {node.metrics?.memoryMb !== null && node.metrics?.memoryMb !== undefined
                  ? `${node.metrics.memoryMb} MB`
                  : <span className="text-text-muted/60 text-[11px]">Unmeasured</span>}
              </div>
            </div>

            <div className="p-2 rounded bg-black/20 border border-border-subtle/30 space-y-0.5">
              <span className="text-[10px] text-text-muted flex items-center gap-1">
                <Activity className="w-3 h-3 text-accent-green" />
                Live Sockets
              </span>
              <div className="font-bold text-text-primary">
                {node.metrics?.connectionsCount !== null && node.metrics?.connectionsCount !== undefined
                  ? `${node.metrics.connectionsCount} Conns`
                  : <span className="text-text-muted/60 text-[11px]">None</span>}
              </div>
            </div>

            <div className="p-2 rounded bg-black/20 border border-border-subtle/30 space-y-0.5">
              <span className="text-[10px] text-text-muted flex items-center gap-1">
                <Activity className="w-3 h-3 text-accent-amber" />
                GPU VRAM
              </span>
              <div className="font-bold text-text-primary">
                {node.metrics?.vramMb !== null && node.metrics?.vramMb !== undefined
                  ? `${node.metrics.vramMb} MB`
                  : <span className="text-text-muted/60 text-[11px]">Unmeasured</span>}
              </div>
            </div>
          </div>
        </div>

        {/* Services List */}
        <div className="space-y-2">
          <div className="text-[11px] font-semibold text-text-muted uppercase tracking-wider">
            Hosted Services ({node.services.length})
          </div>
          <div className="space-y-1.5">
            {node.services.map((svc) => (
              <div
                key={svc.name}
                className="p-2.5 rounded-md bg-surface-elevated/30 border border-border-subtle/40 flex items-center justify-between text-xs"
              >
                <div className="flex items-center gap-2">
                  <span
                    className={`w-2 h-2 rounded-full ${
                      svc.status === 'UP' ? 'bg-accent-green' : 'bg-accent-red'
                    }`}
                  />
                  <div>
                    <span className="font-medium text-text-primary block">{svc.name}</span>
                    {svc.details && (
                      <span className="text-[10px] text-text-muted block">{svc.details}</span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 font-mono text-[11px] text-text-muted">
                  <span className={svc.status === 'UP' ? 'text-accent-blue' : 'text-accent-red'}>
                    {svc.status === 'UP' ? formatLatency(svc.latencyMs) : 'DOWN'}
                  </span>
                  <span className="px-1.5 py-0.5 rounded bg-black/30 border border-border-subtle/30 text-[10px]">
                    {svc.protocol}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
