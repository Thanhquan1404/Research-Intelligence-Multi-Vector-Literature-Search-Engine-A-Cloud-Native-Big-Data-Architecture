import React from 'react';
import { StorageCapacityData } from '../types/storage.types';
import { BucketBreakdownTable } from '../features/storage/BucketBreakdownTable';
import { PostgresTableBreakdown } from '../features/storage/PostgresTableBreakdown';
import { IndexFootprintCard } from '../features/storage/IndexFootprintCard';
import { ProgressBar } from '../components/ui/ProgressBar';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { PieChart } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface StorageDetailsPageProps {
  storage: StorageCapacityData;
}

export const StorageDetailsPage: React.FC<StorageDetailsPageProps> = ({ storage }) => {
  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">
          Storage Analytics & Resource Allocation
        </h2>
        <p className="text-xs text-text-secondary mt-0.5">
          Detailed consumption analytics across MinIO S3 object lakes, PostgreSQL vector tables, and HNSW indexes.
        </p>
      </div>

      {/* Utilization Summary Bar Card */}
      <Card>
        <CardHeader>
          <CardTitle>
            <PieChart className="w-4 h-4 text-accent-teal" />
            <span>Storage Domain Quota Utilization</span>
          </CardTitle>
          <span className="text-xs text-text-muted font-mono">
            Thresholds: 70% Amber Warning • 85% Red Critical
          </span>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <div className="flex justify-between text-xs font-mono mb-1">
              <span className="text-text-primary font-medium">MinIO Raw PDFs Bucket</span>
              <span className="text-text-secondary">
                {formatBytes(storage.rawPdfBucket.bytes)} / {formatBytes(storage.rawPdfBucket.quotaBytes)} ({storage.rawPdfBucket.usagePct.toFixed(1)}%)
              </span>
            </div>
            <ProgressBar value={storage.rawPdfBucket.usagePct} size="md" />
          </div>

          <div>
            <div className="flex justify-between text-xs font-mono mb-1">
              <span className="text-text-primary font-medium">MinIO Parquet Structured Lake</span>
              <span className="text-text-secondary">
                {formatBytes(storage.parquetLakeBucket.bytes)} / {formatBytes(storage.parquetLakeBucket.quotaBytes)} ({storage.parquetLakeBucket.usagePct.toFixed(1)}%)
              </span>
            </div>
            <ProgressBar value={storage.parquetLakeBucket.usagePct} size="md" />
          </div>

          <div>
            <div className="flex justify-between text-xs font-mono mb-1">
              <span className="text-text-primary font-medium">Postgre PgVector</span>
              <span className="text-text-secondary">
                {formatBytes(storage.pgvectorStore.totalBytes)} / {formatBytes(storage.pgvectorStore.quotaBytes)} ({storage.pgvectorStore.usagePct.toFixed(1)}%)
              </span>
            </div>
            <ProgressBar value={storage.pgvectorStore.usagePct} size="md" />
          </div>

          <div>
            <div className="flex justify-between text-xs font-mono mb-1">
              <span className="text-text-primary font-medium">Ubuntu VM Host Disk ({storage.vmHeadroom.vmName})</span>
              <span className="text-text-secondary">
                {storage.vmHeadroom.usedGb.toFixed(1)} GB / {storage.vmHeadroom.totalGb.toFixed(1)} GB ({storage.vmHeadroom.usedPct.toFixed(1)}%)
              </span>
            </div>
            <ProgressBar value={storage.vmHeadroom.usedPct} size="md" />
          </div>
        </CardContent>
      </Card>

      {/* MinIO Bucket Table */}
      <BucketBreakdownTable buckets={storage.bucketsBreakdown} />

      {/* PostgreSQL Table Footprint */}
      <PostgresTableBreakdown tables={storage.postgresTables} />

      {/* Index Memory Footprint */}
      <IndexFootprintCard indexes={storage.indexes} />
    </div>
  );
};
