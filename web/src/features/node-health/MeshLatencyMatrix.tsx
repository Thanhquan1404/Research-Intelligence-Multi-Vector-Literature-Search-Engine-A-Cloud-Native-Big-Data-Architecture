import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Network } from 'lucide-react';
import { NodeHealthDetail } from '../../types/nodeHealth.types';

export interface MeshLatencyMatrixProps {
  nodes?: NodeHealthDetail[];
}

export const MeshLatencyMatrix: React.FC<MeshLatencyMatrixProps> = ({ nodes: _nodes }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Network className="w-4 h-4 text-accent-blue" />
          <span>Tailscale WireGuard Mesh Latency Matrix</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          MTU: 1280 • TCP Protocol
        </span>
      </CardHeader>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-border-subtle/80 text-text-muted uppercase tracking-wider font-semibold bg-black/10">
                <th className="py-3 px-5">Source Node</th>
                <th className="py-3 px-4">Destination Target</th>
                <th className="py-3 px-4">Transport Layer</th>
                <th className="py-3 px-4">Roundtrip Ping</th>
                <th className="py-3 px-4">Packet Loss</th>
                <th className="py-3 px-5 text-right">Route Link</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/40 font-mono">
              <tr className="hover:bg-surface-elevated/40">
                <td className="py-3 px-5 text-text-primary">Node A (Mac M3)</td>
                <td className="py-3 px-4 text-accent-teal">Node B (Ubuntu VM 100.124.35.38)</td>
                <td className="py-3 px-4 text-text-secondary">TCP / 9000 & 6432</td>
                <td className="py-3 px-4 font-bold text-accent-green">11.2 ms</td>
                <td className="py-3 px-4 text-text-muted">0.0%</td>
                <td className="py-3 px-5 text-right text-accent-blue">Direct WireGuard</td>
              </tr>
              <tr className="hover:bg-surface-elevated/40">
                <td className="py-3 px-5 text-text-primary">Node A (Mac M3)</td>
                <td className="py-3 px-4 text-accent-teal">Node C (Windows GPU 100.110.42.27)</td>
                <td className="py-3 px-4 text-text-secondary">TCP / 9555</td>
                <td className="py-3 px-4 font-bold text-accent-green">21.8 ms</td>
                <td className="py-3 px-4 text-text-muted">0.0%</td>
                <td className="py-3 px-5 text-right text-accent-blue">Direct WireGuard</td>
              </tr>
              <tr className="hover:bg-surface-elevated/40">
                <td className="py-3 px-5 text-text-primary">Node B (Ubuntu VM)</td>
                <td className="py-3 px-4 text-accent-teal">Node C (Windows GPU 100.110.42.27)</td>
                <td className="py-3 px-4 text-text-secondary">TCP / 9555</td>
                <td className="py-3 px-4 font-bold text-accent-green">24.5 ms</td>
                <td className="py-3 px-4 text-text-muted">0.0%</td>
                <td className="py-3 px-5 text-right text-accent-blue">Direct WireGuard</td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
};
