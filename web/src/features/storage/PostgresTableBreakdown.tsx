import React from 'react';
import { PostgresTableDetail } from '../../types/storage.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Database } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';

export interface PostgresTableBreakdownProps {
  tables: PostgresTableDetail[];
}

export const PostgresTableBreakdown: React.FC<PostgresTableBreakdownProps> = ({ tables }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Database className="w-4 h-4 text-accent-blue" />
          <span>PostgreSQL 17.12 Table Disk Footprint</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          Database: arxiv_vectors (PgBouncer :6432)
        </span>
      </CardHeader>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-border-subtle/80 text-text-muted uppercase tracking-wider font-semibold bg-black/10">
                <th className="py-3 px-5">Table Name</th>
                <th className="py-3 px-4">Row Count</th>
                <th className="py-3 px-4">Data Size</th>
                <th className="py-3 px-4">Index Size</th>
                <th className="py-3 px-4">Total Footprint</th>
                <th className="py-3 px-5">Domain Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/40">
              {tables.map((t) => (
                <tr key={t.tableName} className="hover:bg-surface-elevated/40 transition-colors">
                  <td className="py-3.5 px-5 font-mono font-medium text-text-primary">
                    {t.tableName}
                  </td>
                  <td className="py-3.5 px-4 font-mono tabular-nums text-text-secondary">
                    {t.rowCount.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 font-mono tabular-nums text-text-primary">
                    {formatBytes(t.dataBytes)}
                  </td>
                  <td className="py-3.5 px-4 font-mono tabular-nums text-accent-purple">
                    {formatBytes(t.indexBytes)}
                  </td>
                  <td className="py-3.5 px-4 font-mono font-bold tabular-nums text-accent-blue">
                    {formatBytes(t.totalBytes)}
                  </td>
                  <td className="py-3.5 px-5 text-text-muted">
                    {t.notes}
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
