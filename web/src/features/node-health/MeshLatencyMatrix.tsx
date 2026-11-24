import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Network } from 'lucide-react';
import { MeshLatencyMatrixData } from '../../types/nodeHealth.types';

export interface MeshLatencyMatrixProps {
  matrix?: MeshLatencyMatrixData | null;
}

export const MeshLatencyMatrix: React.FC<MeshLatencyMatrixProps> = ({ matrix }) => {
  const links = matrix?.links || [];
  const mtu = matrix?.mtu || 1280;

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Network className="w-4 h-4 text-accent-blue" />
          <span>Tailscale WireGuard Mesh Latency Matrix</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          MTU: {mtu} • Active WireGuard Point-to-Point Mesh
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
              {links.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-text-muted">
                    No active mesh telemetry links found.
                  </td>
                </tr>
              ) : (
                links.map((link, idx) => {
                  const isMeasured = link.is_empirically_measured;
                  const hasPing = link.ping_ms !== null && link.ping_ms !== undefined;

                  let pingDisplay: React.ReactNode;

                  if (!hasPing) {
                    if (!isMeasured) {
                      pingDisplay = (
                        <span className="text-text-muted/60 text-[11px]" title="Direct measurement requires telemetry agent on remote peer">
                          Unmeasured (Remote Peer)
                        </span>
                      );
                    } else {
                      pingDisplay = (
                        <span className="font-bold text-accent-red">Offline</span>
                      );
                    }
                  } else {
                    pingDisplay = (
                      <span className="font-bold text-accent-green">
                        {link.ping_ms!.toFixed(1)} ms
                      </span>
                    );
                  }

                  const lossDisplay =
                    link.packet_loss_pct !== null && link.packet_loss_pct !== undefined
                      ? `${link.packet_loss_pct.toFixed(0)}%`
                      : '—';

                  return (
                    <tr key={`${link.source_node}-${link.destination_target}-${idx}`} className="hover:bg-surface-elevated/40">
                      <td className="py-3 px-5 text-text-primary">{link.source_node}</td>
                      <td className="py-3 px-4 text-accent-teal">{link.destination_target}</td>
                      <td className="py-3 px-4 text-text-secondary">{link.transport_layer}</td>
                      <td className="py-3 px-4">{pingDisplay}</td>
                      <td className="py-3 px-4 text-text-muted">{lossDisplay}</td>
                      <td className="py-3 px-5 text-right">
                        <span className="text-accent-blue mr-2">{link.route_link}</span>
                        <span
                          className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-sans ${
                            isMeasured
                              ? 'bg-accent-green/10 text-accent-green border border-accent-green/30'
                              : 'bg-accent-amber/10 text-accent-amber border border-accent-amber/30'
                          }`}
                        >
                          {isMeasured ? 'Direct Probe' : 'Remote Peer'}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
};
