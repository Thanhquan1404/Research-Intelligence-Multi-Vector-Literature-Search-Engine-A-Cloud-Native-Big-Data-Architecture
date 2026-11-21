import React from 'react';
import { IndexDetail } from '../../types/storage.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Cpu, HardDrive } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';
import { Badge } from '../../components/ui/Badge';

export interface IndexFootprintCardProps {
  indexes: IndexDetail[];
  localStagingMb: number;
}

export const IndexFootprintCard: React.FC<IndexFootprintCardProps> = ({
  indexes,
  localStagingMb,
}) => {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Memory-Mapped HNSW & GIN Indexes */}
      <Card>
        <CardHeader>
          <CardTitle>
            <Cpu className="w-4 h-4 text-accent-purple" />
            <span>Memory-Mapped Vector & FTS Indexes</span>
          </CardTitle>
          <Badge variant="purple" size="sm">
            RAM Critical
          </Badge>
        </CardHeader>
        <CardContent className="space-y-3">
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
                  {idx.inMemory ? 'In RAM' : 'On Disk'}
                </span>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Local macOS Staging Cache */}
      <Card>
        <CardHeader>
          <CardTitle>
            <HardDrive className="w-4 h-4 text-accent-teal" />
            <span>Local macOS Staging Footprint</span>
          </CardTitle>
          <span className="text-xs text-text-muted font-mono">
            Host: Apple M3 (Fanless)
          </span>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="p-4 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-text-secondary">
                Total Transient Staging Disk
              </span>
              <span className="text-lg font-bold font-mono text-accent-teal tabular-nums">
                {localStagingMb.toFixed(1)} MB
              </span>
            </div>
            <p className="text-xs text-text-muted leading-relaxed">
              Stores raw PDF responses (`data/raw_responses`) and structured JSON files (`data/arxiv_processing`). Transient PDF files are purged automatically after MinIO commit when Drop-and-Burn is enabled.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs font-mono">
            <div className="p-3 rounded-md bg-black/20 border border-border-subtle/40">
              <span className="text-text-muted block text-[11px]">Raw PDF Staging</span>
              <span className="text-text-primary font-bold">~85.4 MB</span>
            </div>
            <div className="p-3 rounded-md bg-black/20 border border-border-subtle/40">
              <span className="text-text-muted block text-[11px]">Structured JSONs</span>
              <span className="text-text-primary font-bold">~62.1 MB</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
