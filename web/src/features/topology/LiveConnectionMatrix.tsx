import React from 'react';
import { TopologyConnection } from '../../types/topology.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Activity, ArrowRight } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';

export interface LiveConnectionMatrixProps {
  connections: TopologyConnection[];
  selectedConnectionId?: string;
  onSelectConnection: (id: string) => void;
}

export const LiveConnectionMatrix: React.FC<LiveConnectionMatrixProps> = ({
  connections,
  selectedConnectionId,
  onSelectConnection,
}) => {
  return (
    <Card className="h-full flex flex-col">
      <CardHeader>
        <CardTitle>
          <Activity className="w-4 h-4 text-accent-blue" />
          <span>Live Connection Matrix</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          {connections.filter((c) => c.status === 'CONNECTED').length} of {connections.length} Active Links • Real-time Heartbeat
        </span>
      </CardHeader>
      <CardContent className="p-0 flex-1 overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-border-subtle/80 text-text-muted uppercase tracking-wider font-semibold bg-black/15 text-[11px]">
              <th className="py-2.5 px-4 w-10 text-center">#</th>
              <th className="py-2.5 px-4">Source</th>
              <th className="py-2.5 px-2 w-8 text-center text-text-muted"></th>
              <th className="py-2.5 px-4">Destination</th>
              <th className="py-2.5 px-4">Protocol</th>
              <th className="py-2.5 px-4">Status</th>
              <th className="py-2.5 px-4 text-right">Latency</th>
              <th className="py-2.5 px-4">Last Heartbeat</th>
              <th className="py-2.5 px-4 text-center">Note</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle/40 font-mono text-xs">
            {connections.map((conn) => {
              const isSelected = conn.id === selectedConnectionId;
              const isDisconnected = conn.status === 'DISCONNECTED';
              const isDegraded = conn.status === 'DEGRADED';

              let rowClass = 'hover:bg-surface-elevated/50 cursor-pointer transition-colors';
              if (isSelected) {
                rowClass = 'bg-accent-blue/15 border-l-2 border-l-accent-blue text-text-primary';
              } else if (isDisconnected) {
                rowClass = 'bg-accent-red/10 text-accent-red hover:bg-accent-red/15';
              }

              return (
                <tr
                  key={conn.id}
                  onClick={() => onSelectConnection(conn.id)}
                  className={rowClass}
                >
                  <td className="py-2.5 px-4 text-center text-text-muted font-semibold">
                    {conn.index}
                  </td>
                  <td className="py-2.5 px-4 font-medium text-text-primary">
                    {conn.sourceName}
                  </td>
                  <td className="py-2.5 px-2 text-center text-text-muted">
                    <ArrowRight className="w-3.5 h-3.5 inline opacity-70" />
                  </td>
                  <td className="py-2.5 px-4 text-accent-teal font-medium">
                    {conn.destinationName}
                  </td>
                  <td className="py-2.5 px-4 text-text-secondary">
                    {conn.protocol}
                  </td>
                  <td className="py-2.5 px-4">
                    <div className="flex items-center gap-1.5">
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
                            ? 'text-accent-red font-semibold'
                            : isDegraded
                            ? 'text-accent-yellow'
                            : 'text-accent-green'
                        }
                      >
                        {conn.status === 'CONNECTED'
                          ? 'Connected'
                          : conn.status === 'DISCONNECTED'
                          ? 'Disconnected'
                          : 'Degraded'}
                      </span>
                    </div>
                  </td>
                  <td className="py-2.5 px-4 text-right tabular-nums font-bold">
                    {conn.latencyMs !== undefined && conn.latencyMs !== null ? (
                      <span className="text-accent-green">{conn.latencyMs} ms</span>
                    ) : (
                      <span className="text-accent-red">—</span>
                    )}
                  </td>
                  <td className="py-2.5 px-4 text-text-muted text-[11px]">
                    {conn.lastHeartbeat}
                  </td>
                  <td className="py-2.5 px-4 text-center">
                    {isDisconnected ? (
                      <Badge variant="critical" size="sm">
                        OFFLINE
                      </Badge>
                    ) : isDegraded ? (
                      <Badge variant="warning" size="sm">
                        DEGRADED
                      </Badge>
                    ) : (
                      <span className="text-text-muted font-mono text-[11px]">ACTIVE</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
};
