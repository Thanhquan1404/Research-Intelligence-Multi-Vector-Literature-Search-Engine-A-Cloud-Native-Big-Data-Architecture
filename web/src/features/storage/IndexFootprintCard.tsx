import React from 'react';
import { IndexDetail } from '../../types/storage.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Cpu } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';
import { Badge } from '../../components/ui/Badge';

export interface IndexFootprintCardProps {
  indexes: IndexDetail[];
}

export const IndexFootprintCard: React.FC<IndexFootprintCardProps> = ({ indexes }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Cpu className="w-4 h-4 text-accent-purple" />
          <span>Memory-Mapped Vector & FTS Indexes (Ubuntu VM)</span>
        </CardTitle>
        <Badge variant="purple" size="sm">
          RAM Critical
        </Badge>
      </CardHeader>
      <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {indexes.map((idx) => (
          <div
            key={idx.indexName}
            className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between gap-3"
          >
            <div className="space-y-0.5">
              <div className="text-xs font-mono font-medium text-text-primary">
                {idx.indexName}
              </div>
              <div className="text-[11px] text-text-muted">
                Table: <span className="text-text-secondary">{idx.tableName}</span> • Type: {idx.type}
              </div>
            </div>
            <div className="text-right">
              <div className="text-xs font-mono font-bold text-accent-purple tabular-nums">
                {formatBytes(idx.sizeBytes)}
              </div>
              <span className="text-[10px] text-accent-teal uppercase font-mono">
                {idx.inMemory !== undefined ? (idx.inMemory ? 'In RAM' : 'On Disk') : idx.type}
              </span>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
};
