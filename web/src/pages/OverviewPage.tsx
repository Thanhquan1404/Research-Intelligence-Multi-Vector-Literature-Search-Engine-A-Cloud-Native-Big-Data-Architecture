import React from 'react';
import { TelemetrySnapshot } from '../types/telemetry.types';
import { StorageMetricCard } from '../features/overview/StorageMetricCard';
import { NodeHealthSummaryStrip } from '../features/overview/NodeHealthSummaryStrip';
import { StorageGrowthAreaChart } from '../components/charts/StorageGrowthAreaChart';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { HardDrive, FileSpreadsheet, Database, Server, TrendingUp } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface OverviewPageProps {
  snapshot: TelemetrySnapshot;
  onNavigateToPurge?: () => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({ snapshot }) => {
  const { storage, nodes, growthHistory } = snapshot;

  return (
    <div className="space-y-6">
      {/* Page Title & Context Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">
          System Overview & Capacity Dashboard
        </h2>
        <p className="text-xs text-text-secondary mt-0.5">
          Real-time lakehouse telemetry, storage thresholds, and 3-node distributed mesh status.
        </p>
      </div>

      {/* Top Hero 4-Column Storage Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {/* Card 1: MinIO Raw PDFs */}
        <StorageMetricCard
          title="MinIO Raw PDFs"
          icon={<HardDrive className="w-4 h-4 text-accent-teal" />}
          consumedText={formatBytes(storage.rawPdfBucket.bytes)}
          quotaText={storage.rawPdfBucket.quotaBytes ? formatBytes(storage.rawPdfBucket.quotaBytes) : undefined}
          percentage={storage.rawPdfBucket.usagePct ?? 0}
          itemCountText={`${storage.rawPdfBucket.objectCount.toLocaleString()} PDF files`}
          tagText="~2-5 MB/paper • Prune candidate"
        />

        {/* Card 2: MinIO Parquet Lake */}
        <StorageMetricCard
          title="MinIO Parquet Lake"
          icon={<FileSpreadsheet className="w-4 h-4 text-accent-blue" />}
          consumedText={formatBytes(storage.parquetLakeBucket.bytes)}
          quotaText={storage.parquetLakeBucket.quotaBytes ? formatBytes(storage.parquetLakeBucket.quotaBytes) : undefined}
          percentage={storage.parquetLakeBucket.usagePct ?? 0}
          itemCountText={`${(storage.parquetLakeBucket.tableCount ?? storage.parquetLakeBucket.objectCount ?? 0).toLocaleString()} IMRaD tables`}
          tagText="Columnar Snappy • 3.4x compressed"
        />

        {/* Card 3: Postgre PgVector */}
        <StorageMetricCard
          title="Postgre PgVector"
          icon={<Database className="w-4 h-4 text-accent-purple" />}
          consumedText={formatBytes(storage.pgvectorStore.totalBytes)}
          quotaText={storage.pgvectorStore.quotaBytes ? formatBytes(storage.pgvectorStore.quotaBytes) : undefined}
          percentage={storage.pgvectorStore.usagePct ?? 0}
          itemCountText={`${storage.pgvectorStore.embeddingsRows.toLocaleString()} vectorized papers`}
          tagText="768-dim SPECTER2 + 11 Indexes"
        />

        {/* Card 4: Ubuntu VM Headroom */}
        <StorageMetricCard
          title={`Ubuntu VM Host Disk (${storage.vmHeadroom.vmName})`}
          icon={<Server className="w-4 h-4 text-accent-green" />}
          consumedText={`${storage.vmHeadroom.usedGb.toFixed(1)} GB`}
          quotaText={`${storage.vmHeadroom.totalGb.toFixed(1)} GB`}
          percentage={storage.vmHeadroom.usedPct}
          itemCountText={`${storage.vmHeadroom.availableGb.toFixed(1)} GB available`}
          tagText={`Host: ${storage.vmHeadroom.host}`}
        />
      </div>

      {/* Storage Growth Trajectory Chart */}
      <Card>
        <CardHeader>
          <CardTitle>
            <TrendingUp className="w-4 h-4 text-accent-blue" />
            <span>Cumulative Storage Growth Trajectory (Past 6 Hours)</span>
          </CardTitle>
          <div className="flex items-center gap-4 text-xs font-mono">
            <span className="flex items-center gap-1.5 text-accent-blue">
              <span className="w-2.5 h-2.5 rounded-sm bg-accent-blue" />
              Total Lake (GB)
            </span>
            <span className="flex items-center gap-1.5 text-accent-teal">
              <span className="w-2.5 h-2.5 rounded-sm bg-accent-teal" />
              Raw PDFs (GB)
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <StorageGrowthAreaChart data={growthHistory} height={220} />
        </CardContent>
      </Card>

      {/* Distributed Node Health Strip */}
      <NodeHealthSummaryStrip nodes={nodes} />
    </div>
  );
};
