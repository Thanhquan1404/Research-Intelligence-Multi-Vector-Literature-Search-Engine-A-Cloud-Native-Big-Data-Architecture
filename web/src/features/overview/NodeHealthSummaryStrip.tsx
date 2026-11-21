import React from 'react';
import { NodeHealthDetail } from '../../types/nodeHealth.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Server, Activity } from 'lucide-react';
import { formatLatency } from '../../utils/formatLatency';

export interface NodeHealthSummaryStripProps {
  nodes: NodeHealthDetail[];
}

export const NodeHealthSummaryStrip: React.FC<NodeHealthSummaryStripProps> = ({ nodes }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Server className="w-4 h-4 text-accent-blue" />
          <span>Distributed Mesh Node Status</span>
        </CardTitle>
        <div className="flex items-center gap-1.5 text-xs text-text-muted font-mono">
          <Activity className="w-3.5 h-3.5 text-accent-green" />
          <span>3 Nodes Active</span>
        </div>
      </CardHeader>
      <CardContent className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {nodes.map((node) => {
          const isHealthy = node.status === 'HEALTHY';
          return (
            <div
              key={node.id}
              className="p-3.5 rounded-lg bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between gap-3 hover:border-slate-500/60 transition-colors"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span
                    className={`w-2 h-2 rounded-full ${
                      isHealthy ? 'bg-accent-green animate-pulse' : 'bg-accent-red'
                    }`}
                  />
                  <span className="text-xs font-semibold text-text-primary">
                    {node.name}
                  </span>
                </div>
                <div className="text-[11px] text-text-muted font-mono">
                  {node.host} • {node.role}
                </div>
              </div>

              <div className="text-right">
                <div className="text-xs font-mono font-bold text-accent-blue tabular-nums">
                  {formatLatency(node.pingMs)}
                </div>
                <span className="text-[10px] text-accent-green font-semibold uppercase tracking-wider">
                  {node.status}
                </span>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
};
