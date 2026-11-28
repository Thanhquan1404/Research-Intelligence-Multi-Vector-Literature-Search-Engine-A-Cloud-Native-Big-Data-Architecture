import React from 'react';
import { BucketDetail } from '../../types/storage.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { HardDrive } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';

export interface BucketBreakdownTableProps {
  buckets: BucketDetail[];
}

export const BucketBreakdownTable: React.FC<BucketBreakdownTableProps> = ({ buckets }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <HardDrive className="w-4 h-4 text-accent-teal" />
          <span>MinIO S3 Object Storage Buckets</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          Endpoint: 100.124.35.38:9000
        </span>
      </CardHeader>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-border-subtle/80 text-text-muted uppercase tracking-wider font-semibold bg-black/10">
                <th className="py-3 px-5">Bucket Name</th>
                <th className="py-3 px-4">Objects</th>
                <th className="py-3 px-4">Total Storage</th>
                <th className="py-3 px-4">Avg File Size</th>
                <th className="py-3 px-4">Format / Compression</th>
                <th className="py-3 px-5 text-right">Last Activity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/40">
              {buckets.map((b) => (
                <tr key={b.name} className="hover:bg-surface-elevated/40 transition-colors">
                  <td className="py-3.5 px-5 font-mono font-medium text-accent-blue">
                    {b.name}
                  </td>
                  <td className="py-3.5 px-4 font-mono tabular-nums text-text-primary">
                    {b.objectCount.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 font-mono font-bold tabular-nums text-accent-teal">
                    {formatBytes(b.bytes)}
                  </td>
                  <td className="py-3.5 px-4 font-mono tabular-nums text-text-secondary">
                    {formatBytes(b.avgSizeKb * 1000)}
                  </td>
                  <td className="py-3.5 px-4 text-text-secondary">
                    {b.compressionRatio || 'Standard'}
                  </td>
                  <td className="py-3.5 px-5 text-right font-mono text-text-muted">
                    {new Date(b.lastIngestedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
};
