import React from 'react';
import { NodeHealthDetail } from '../../types/nodeHealth.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Server, Activity } from 'lucide-react';
import { formatLatency } from '../../utils/formatLatency';
import { Badge } from '../../components/ui/Badge';

export interface NodeTopologyCardProps {
  node: NodeHealthDetail;
}

export const NodeTopologyCard: React.FC<NodeTopologyCardProps> = ({ node }) => {
  const isHealthy = node.status === 'HEALTHY';

  return (
    <Card className="flex flex-col justify-between">
      <CardHeader>
        <CardTitle>
          <Server className="w-4 h-4 text-accent-blue" />
          <span>{node.name}</span>
        </CardTitle>
        <Badge variant={isHealthy ? 'normal' : 'critical'} size="sm">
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
            <span className="text-text-secondary">{node.os}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-text-muted">Hardware:</span>
            <span className="text-text-secondary truncate max-w-[200px]">{node.hardware}</span>
          </div>
        </div>

        {/* Live Network Latency */}
        <div className="flex items-center justify-between p-3 rounded-lg bg-black/20 border border-border-subtle/40">
          <div className="flex items-center gap-2 text-xs text-text-secondary">
            <Activity className="w-4 h-4 text-accent-teal" />
            <span>Tailscale WireGuard Ping</span>
          </div>
          <span className="font-mono font-bold text-accent-teal tabular-nums text-sm">
            {formatLatency(node.pingMs)}
          </span>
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
                  <span className="font-medium text-text-primary">{svc.name}</span>
                </div>
                <div className="flex items-center gap-2 font-mono text-[11px] text-text-muted">
                  <span className="text-accent-blue">{formatLatency(svc.latencyMs)}</span>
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
