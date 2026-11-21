import React, { useState } from 'react';
import { mockTopologyConnections } from '../mock/mockTopologyData';
import { TopologyDiagram } from '../features/topology/TopologyDiagram';
import { LiveConnectionMatrix } from '../features/topology/LiveConnectionMatrix';
import { ConnectionInspector } from '../features/topology/ConnectionInspector';

export interface SystemTopologyPageProps {
  onNavigateToStorage?: () => void;
  lastUpdated?: string;
}

export const SystemTopologyPage: React.FC<SystemTopologyPageProps> = ({
  lastUpdated = '8:33:45 PM',
}) => {
  const [connections] = useState(mockTopologyConnections);
  const [selectedConnectionId, setSelectedConnectionId] = useState<string>('conn-7');

  const selectedConnection = connections.find((c) => c.id === selectedConnectionId) || connections[0];

  return (
    <div className="space-y-6">
      {/* Page Title & Context Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">
          System Topology & Service Connectivity
        </h2>
        <p className="text-xs text-text-secondary mt-0.5">
          Live WireGuard connection matrix, inter-service protocol mesh, and dynamic TCP/HTTP heartbeat diagnostics.
        </p>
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
            <span>Connected</span>
          </div>
          <div className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-yellow" />
            <span>Degraded</span>
          </div>
          <div className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-red animate-pulse" />
            <span>Disconnected</span>
          </div>
        </div>

        <div className="flex items-center gap-4 text-text-muted text-[11px]">
          <span>Last Updated: {lastUpdated}</span>
          <span className="text-border-subtle">|</span>
          <span>
            Global Latency:{' '}
            <strong className="text-accent-green font-bold">18 ms</strong>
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
          <ConnectionInspector connection={selectedConnection} />
        </div>
      </div>
    </div>
  );
};
