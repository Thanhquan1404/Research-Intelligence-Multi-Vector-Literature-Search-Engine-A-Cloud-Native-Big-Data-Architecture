import React from 'react';
import { StorageCapacityData } from '../types/storage.types';
import { useStorageDetails } from '../hooks/useStorageDetails';
import { BucketBreakdownTable } from '../features/storage/BucketBreakdownTable';
import { PostgresTableBreakdown } from '../features/storage/PostgresTableBreakdown';
import { IndexFootprintCard } from '../features/storage/IndexFootprintCard';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { ConnectionStatusBadge } from '../components/ui/ConnectionStatusBadge';
import { EmptyState } from '../components/ui/EmptyState';
import { PieChart, HardDrive, Database } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface StorageDetailsPageProps {
  storage?: StorageCapacityData;
}

export const StorageDetailsPage: React.FC<StorageDetailsPageProps> = ({ storage: propStorage }) => {
  const { storage: liveStorage, isApiConnected, lastSyncedAt, isInitialLoading } =
    useStorageDetails(3000);

  const storage = propStorage ?? liveStorage;
  const connected = propStorage ? true : isApiConnected;

  const rawObjectCount = storage?.rawPdfBucket.objectCount ?? null;
  const parquetCount =
    storage?.parquetLakeBucket.objectCount ?? storage?.parquetLakeBucket.tableCount ?? null;

  return (
    <div className="space-y-6">
      {/* Page Title & Standardized 2-State Connection Status */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">
            Storage Analytics &amp; Resource Allocation
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Detailed consumption analytics across MinIO S3 object lakes, PostgreSQL vector tables, and HNSW indexes.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <ConnectionStatusBadge isConnected={connected} />
          {lastSyncedAt && (
            <span className="text-[11px] font-mono text-text-muted hidden md:inline">
              Synced: {lastSyncedAt}
            </span>
          )}
        </div>
      </div>

      {!storage && !isInitialLoading ? (
        <Card>
          <CardContent className="p-10">
            <EmptyState
              title="Storage Telemetry Unavailable"
              description="Backend storage endpoints are not connected. Zero mock fallback data is displayed."
            />
          </CardContent>
        </Card>
      ) : (
        <>
          {/* Section 1: Storage Domain Utilization */}
          <Card>
            <CardHeader>
              <CardTitle>
                <PieChart className="w-4 h-4 text-accent-teal" />
                <span>Storage Domain Utilization</span>
              </CardTitle>
              <span className="text-xs text-text-muted font-mono">
                Live VM Telemetry • Observable Lake &amp; Vector Stores
              </span>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* MinIO Raw PDFs */}
              <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-accent-teal/15 border border-accent-teal/30 flex items-center justify-center flex-shrink-0">
                    <HardDrive className="w-4 h-4 text-accent-teal" />
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-text-primary">MinIO Raw PDFs</div>
                    <div className="text-[11px] text-text-muted font-mono">
                      Transient blob staging lake •{' '}
                      {rawObjectCount !== null ? `${rawObjectCount.toLocaleString()} PDF files` : '—'}
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold font-mono text-accent-teal">
                    {storage ? formatBytes(storage.rawPdfBucket.bytes) : '—'}
                  </div>
                  <div className="text-[10px] text-text-muted font-mono uppercase">
                    Raw Staging Lake
                  </div>
                </div>
              </div>

              {/* MinIO Parquet Lake */}
              <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
                    <Database className="w-4 h-4 text-accent-blue" />
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-text-primary">MinIO Parquet Lake</div>
                    <div className="text-[11px] text-text-muted font-mono">
                      Snappy columnar partitions •{' '}
                      {parquetCount !== null ? `${parquetCount.toLocaleString()} IMRaD tables` : '—'}
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold font-mono text-accent-blue">
                    {storage ? formatBytes(storage.parquetLakeBucket.bytes) : '—'}
                  </div>
                  <div className="text-[10px] text-text-muted font-mono uppercase">
                    Snappy Columnar
                  </div>
                </div>
              </div>

              {/* PostgreSQL pgvector */}
              <div className="p-3 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-accent-purple/15 border border-accent-purple/30 flex items-center justify-center flex-shrink-0">
                    <Database className="w-4 h-4 text-accent-purple" />
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-text-primary">PostgreSQL pgvector</div>
                    <div className="text-[11px] text-text-muted font-mono">
                      {storage
                        ? `${storage.pgvectorStore.embeddingsRows.toLocaleString()} vectors • ${storage.pgvectorStore.chunksRows.toLocaleString()} chunks • HNSW & GIN indexes`
                        : '—'}
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold font-mono text-accent-purple">
                    {storage ? formatBytes(storage.pgvectorStore.totalBytes) : '—'}
                  </div>
                  <div className="text-[10px] text-text-muted font-mono uppercase">
                    Relational Footprint
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <BucketBreakdownTable buckets={storage?.bucketsBreakdown ?? []} />
          <PostgresTableBreakdown tables={storage?.postgresTables ?? []} />
          <IndexFootprintCard indexes={storage?.indexes ?? []} />
        </>
      )}
    </div>
  );
};
