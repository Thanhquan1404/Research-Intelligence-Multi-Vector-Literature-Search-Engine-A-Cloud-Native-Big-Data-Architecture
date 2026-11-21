import React from 'react';
import { NodeHealthDetail } from '../types/nodeHealth.types';
import { NodeTopologyCard } from '../features/node-health/NodeTopologyCard';
import { MeshLatencyMatrix } from '../features/node-health/MeshLatencyMatrix';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Activity, ShieldCheck, Zap } from 'lucide-react';

export interface NodeHealthPageProps {
  nodes: NodeHealthDetail[];
}

export const NodeHealthPage: React.FC<NodeHealthPageProps> = ({ nodes }) => {
  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">
          Distributed Node Health & Mesh Connectivity
        </h2>
        <p className="text-xs text-text-secondary mt-0.5">
          Live WireGuard connection status, service availability, and roundtrip network latency across compute hosts.
        </p>
      </div>

      {/* 3 Large Node Cards Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {nodes.map((node) => (
          <NodeTopologyCard key={node.id} node={node} />
        ))}
      </div>

      {/* Mesh Latency Table */}
      <MeshLatencyMatrix nodes={nodes} />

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
