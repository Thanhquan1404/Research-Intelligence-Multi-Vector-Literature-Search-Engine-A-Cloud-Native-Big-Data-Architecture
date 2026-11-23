import React from 'react';
import { StorageCapacityData } from '../types/storage.types';
import { useStorageDetails } from '../hooks/useStorageDetails';
import { BucketBreakdownTable } from '../features/storage/BucketBreakdownTable';
import { PostgresTableBreakdown } from '../features/storage/PostgresTableBreakdown';
import { IndexFootprintCard } from '../features/storage/IndexFootprintCard';
import { ProgressBar } from '../components/ui/ProgressBar';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { PieChart, HardDrive, Database, Server, RefreshCw } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface StorageDetailsPageProps {
  storage?: StorageCapacityData;
}

export const StorageDetailsPage: React.FC<StorageDetailsPageProps> = ({ storage: propStorage }) => {
  // Use live hook connecting to the 4 split endpoints with fallback capability
  const { storage: liveStorage, connectionStatus, lastSyncedAt, refresh } = useStorageDetails(3000);

  // If a parent passes storage snapshot, use it; otherwise use live hook storage
  const storage = propStorage || liveStorage;

  const rawObjectCount = storage.rawPdfBucket.objectCount ?? 3512;
  const parquetCount = storage.parquetLakeBucket.objectCount ?? storage.parquetLakeBucket.tableCount ?? 3512;

  return (
    <div className="space-y-6">
      {/* Page Title & Live Connection Indicator */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">
            Storage Analytics & Resource Allocation
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Detailed consumption analytics across MinIO S3 object lakes, PostgreSQL vector tables, and HNSW indexes.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Badge
            variant={
              connectionStatus === 'CONNECTED'
                ? 'normal'
                : connectionStatus === 'DEGRADED'
                ? 'warning'
                : 'info'
            }
            size="sm"
          >
            <span className="flex items-center gap-1.5 font-mono">
              <span
                className={`w-2 h-2 rounded-full ${
                  connectionStatus === 'CONNECTED'
                    ? 'bg-accent-green animate-pulse'
                    : connectionStatus === 'DEGRADED'
                    ? 'bg-accent-amber'
                    : 'bg-accent-blue'
                }`}
              />
              {connectionStatus === 'CONNECTED'
                ? 'API Connected'
                : connectionStatus === 'DEGRADED'
                ? 'API Degraded'
                : 'API Fallback Mode'}
            </span>
          </Badge>

          {lastSyncedAt && (
            <span className="text-[11px] font-mono text-text-muted hidden md:inline">
              Synced: {lastSyncedAt}
            </span>
          )}

          <button
            type="button"
            onClick={() => refresh()}
            title="Refresh Storage Metrics"
            className="p-1.5 rounded-lg bg-surface-elevated hover:bg-surface border border-border-subtle text-text-secondary hover:text-text-primary transition-colors cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Section 1: Storage Domain Quota Utilization */}
      <Card>
        <CardHeader>
          <CardTitle>
            <PieChart className="w-4 h-4 text-accent-teal" />
            <span>Storage Domain Quota Utilization</span>
          </CardTitle>
          <span className="text-xs text-text-muted font-mono">
            Host Headroom: 70% Amber Warning • 85% Red Critical
          </span>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* MinIO Raw PDFs Bucket (Actual consumption only; no fake quota) */}
          <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-accent-teal/15 border border-accent-teal/30 flex items-center justify-center flex-shrink-0">
                <HardDrive className="w-4 h-4 text-accent-teal" />
              </div>
              <div>
                <div className="text-xs font-semibold text-text-primary">MinIO Raw PDFs Bucket</div>
                <div className="text-[11px] text-text-muted font-mono">
                  Transient blob staging lake • {rawObjectCount.toLocaleString()} PDF documents
                </div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-sm font-bold font-mono text-accent-teal">
                {formatBytes(storage.rawPdfBucket.bytes)}
              </div>
              <div className="text-[10px] text-text-muted font-mono uppercase">
                Active Ingestion Lake
              </div>
            </div>
          </div>

          {/* MinIO Parquet Structured Lake (Actual consumption only; no fake quota) */}
          <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
                <Database className="w-4 h-4 text-accent-blue" />
              </div>
              <div>
                <div className="text-xs font-semibold text-text-primary">MinIO Parquet Structured Lake</div>
                <div className="text-[11px] text-text-muted font-mono">
                  Snappy columnar partitions • {parquetCount.toLocaleString()} structured tables
                </div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-sm font-bold font-mono text-accent-blue">
                {formatBytes(storage.parquetLakeBucket.bytes)}
              </div>
              <div className="text-[10px] text-text-muted font-mono uppercase">
                Snappy Columnar
              </div>
            </div>
          </div>

          {/* Postgre PgVector (Actual consumption only; no fake quota) */}
          <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-accent-purple/15 border border-accent-purple/30 flex items-center justify-center flex-shrink-0">
                <Database className="w-4 h-4 text-accent-purple" />
              </div>
              <div>
                <div className="text-xs font-semibold text-text-primary">Postgre PgVector</div>
                <div className="text-[11px] text-text-muted font-mono">
                  {storage.pgvectorStore.embeddingsRows.toLocaleString()} vectors • {storage.pgvectorStore.chunksRows.toLocaleString()} chunks • HNSW & GIN indexes
                </div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-sm font-bold font-mono text-accent-purple">
                {formatBytes(storage.pgvectorStore.totalBytes)}
              </div>
              <div className="text-[10px] text-text-muted font-mono uppercase">
                Relational Footprint
              </div>
            </div>
          </div>

          {/* Ubuntu VM Host Disk (ONLY entity with maximum capacity & real progress bar) */}
          <div className="pt-2">
            <div className="flex items-center justify-between text-xs font-mono mb-1.5">
              <span className="text-text-primary font-bold flex items-center gap-1.5">
                <Server className="w-3.5 h-3.5 text-accent-amber" />
                <span>Ubuntu VM Host Disk ({storage.vmHeadroom.vmName})</span>
              </span>
              <span className="text-text-secondary">
                {storage.vmHeadroom.usedGb.toFixed(1)} GB / {storage.vmHeadroom.totalGb.toFixed(1)} GB (
                <strong
                  className={
                    storage.vmHeadroom.usedPct >= 85
                      ? 'text-accent-red font-bold'
                      : storage.vmHeadroom.usedPct >= 70
                      ? 'text-accent-amber font-bold'
                      : 'text-accent-green'
                  }
                >
                  {storage.vmHeadroom.usedPct.toFixed(1)}%
                </strong>
                )
              </span>
            </div>
            <ProgressBar value={storage.vmHeadroom.usedPct} size="md" />
          </div>
        </CardContent>
      </Card>

      {/* Section 2: MinIO Bucket Table */}
      <BucketBreakdownTable buckets={storage.bucketsBreakdown} />

      {/* Section 3: PostgreSQL Table Footprint */}
      <PostgresTableBreakdown tables={storage.postgresTables} />

      {/* Section 4: Index Memory Footprint */}
      <IndexFootprintCard indexes={storage.indexes} />
    </div>
  );
};
