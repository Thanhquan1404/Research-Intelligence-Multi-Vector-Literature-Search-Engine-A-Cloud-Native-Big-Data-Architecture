import React, { useState, useEffect } from 'react';
import { TelemetrySnapshot } from '../types/telemetry.types';
import { StorageGrowthUnit } from '../types/storage.types';
import { useOverviewData } from '../hooks/useOverviewData';
import { StorageMetricCard } from '../features/overview/StorageMetricCard';
import { StorageGrowthAreaChart } from '../components/charts/StorageGrowthAreaChart';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { ConnectionStatusBadge } from '../components/ui/ConnectionStatusBadge';
import { HardDrive, FileSpreadsheet, Database, Server, TrendingUp, AlertCircle, X } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface OverviewPageProps {
  snapshot?: TelemetrySnapshot;
  onNavigateToPurge?: () => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = () => {
  const {
    domainData,
    growthPoints,
    unit,
    setUnit,
    errorMessage,
    lastSyncedAt,
  } = useOverviewData();

  const isApiConnected = !errorMessage && domainData !== null;

  const [showErrorToast, setShowErrorToast] = useState<boolean>(false);

  useEffect(() => {
    if (errorMessage) {
      setShowErrorToast(true);
      const timer = setTimeout(() => {
        setShowErrorToast(false);
      }, 8000);
      return () => clearTimeout(timer);
    } else {
      setShowErrorToast(false);
    }
  }, [errorMessage]);

  return (
    <div className="space-y-6 relative">
      {/* Top-Right Floating Error Toast Notification */}
      {showErrorToast && errorMessage && (
        <div className="fixed top-5 right-5 z-50 max-w-sm sm:max-w-md w-full animate-in fade-in slide-in-from-top-4 duration-300">
          <div className="bg-surface-card/95 backdrop-blur-md border border-accent-red/50 shadow-2xl rounded-xl p-4 flex items-start gap-3 text-xs">
            <AlertCircle className="w-5 h-5 text-accent-red shrink-0 mt-0.5" />
            <div className="flex-1 space-y-1">
              <div className="font-bold text-text-primary text-sm flex items-center justify-between">
                <span>Overview Telemetry Error</span>
                <span className="text-[10px] text-accent-red font-mono uppercase tracking-wider">
                  Network Failure
                </span>
              </div>
              <p className="text-text-secondary leading-relaxed font-mono text-[11px] break-words">
                {errorMessage}
              </p>
              <div className="pt-2 flex items-center gap-2">
                <button
                  onClick={() => setShowErrorToast(false)}
                  className="px-2 py-1 rounded-md hover:bg-surface-elevated text-text-muted hover:text-text-primary transition-colors"
                >
                  Dismiss
                </button>
              </div>
            </div>
            <button
              onClick={() => setShowErrorToast(false)}
              className="text-text-muted hover:text-text-primary p-0.5"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Page Title & Standardized 2-State Connection Status */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">
            System Overview &amp; Capacity
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Real-time lakehouse telemetry, storage growth trajectory, and temporal analytics.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <ConnectionStatusBadge isConnected={isApiConnected} />
          {lastSyncedAt && (
            <span className="text-[11px] text-text-muted font-mono hidden md:inline">
              Synced: {lastSyncedAt}
            </span>
          )}
        </div>
      </div>

      {/* SECTION 1: Capacity Dashboard (Storage Domain Utilization) */}
      <div className={`grid grid-cols-1 gap-4 ${domainData?.vm_host_disk ? 'sm:grid-cols-2 xl:grid-cols-4' : 'sm:grid-cols-3'}`}>
        {/* Card 1: MinIO Raw PDFs */}
        <StorageMetricCard
          title="MinIO Raw PDFs"
          icon={<HardDrive className="w-4 h-4 text-accent-teal" />}
          consumedText={domainData ? formatBytes(domainData.raw_pdf_bucket.bytes) : '—'}
          percentage={undefined}
          itemCountText={domainData ? `${domainData.raw_pdf_bucket.object_count.toLocaleString()} PDF files` : '—'}
          tagText="Raw staging lake"
        />

        {/* Card 2: MinIO Parquet Lake */}
        <StorageMetricCard
          title="MinIO Parquet Lake"
          icon={<FileSpreadsheet className="w-4 h-4 text-accent-blue" />}
          consumedText={domainData ? formatBytes(domainData.parquet_lake_bucket.bytes) : '—'}
          percentage={undefined}
          itemCountText={domainData ? `${domainData.parquet_lake_bucket.object_count.toLocaleString()} IMRaD tables` : '—'}
          tagText="Snappy columnar"
        />

        {/* Card 3: PostgreSQL pgvector */}
        <StorageMetricCard
          title="PostgreSQL pgvector"
          icon={<Database className="w-4 h-4 text-accent-purple" />}
          consumedText={domainData ? formatBytes(domainData.pgvector_store.total_bytes) : '—'}
          percentage={undefined}
          itemCountText={domainData ? `${domainData.pgvector_store.embeddings_rows.toLocaleString()} vectorized papers` : '—'}
          tagText="768-dim SPECTER2 + Indexes"
        />

        {/* Card 4: Ubuntu VM Headroom (Rendered only if dynamic telemetry is provided by backend) */}
        {domainData?.vm_host_disk && (
          <StorageMetricCard
            title={`Ubuntu VM Host Disk (${domainData.vm_host_disk.vm_name ?? 'Node B'})`}
            icon={<Server className="w-4 h-4 text-accent-green" />}
            consumedText={formatBytes(domainData.vm_host_disk.used_bytes)}
            quotaText={formatBytes(domainData.vm_host_disk.total_bytes)}
            percentage={domainData.vm_host_disk.used_pct}
            itemCountText={`${formatBytes(domainData.vm_host_disk.available_bytes)} available`}
            tagText={`Host: ${domainData.vm_host_disk.host}`}
          />
        )}
      </div>

      {/* SECTION 2: Cumulative Storage Growth Trajectory */}
      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
          <div className="flex items-center gap-2">
            <CardTitle>
              <TrendingUp className="w-4 h-4 text-accent-blue" />
              <span>Cumulative Storage Growth Trajectory</span>
            </CardTitle>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            {/* Legend */}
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

            {/* Timeframe Unit Dropdown Selector */}
            <div className="flex items-center gap-2">
              <label htmlFor="storage-timeframe-select" className="text-xs text-text-muted font-mono">
                Unit:
              </label>
              <select
                id="storage-timeframe-select"
                value={unit}
                onChange={(e) => setUnit(e.target.value as StorageGrowthUnit)}
                className="bg-surface-elevated border border-border-subtle/80 text-text-primary text-xs font-mono rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-accent-blue cursor-pointer"
              >
                <option value="6h">Past 6 Hours (15m)</option>
                <option value="hours">Hours Unit (Past 7 Days)</option>
                <option value="weeks">Weeks Unit (Past 3 Months)</option>
                <option value="months">Months Unit (Past 12 Months)</option>
                <option value="years">Years Unit (Past 10 Years)</option>
              </select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <StorageGrowthAreaChart data={growthPoints} unit={unit} height={240} />
        </CardContent>
      </Card>
    </div>
  );
};
