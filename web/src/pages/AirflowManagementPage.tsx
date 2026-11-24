import React, { useState } from 'react';
import { RefreshCw, Calendar, CheckCircle2 } from 'lucide-react';
import { AirflowPinwheelLogo } from '../features/airflow/AirflowPinwheelLogo';
import { AirflowHeroKpiStrip } from '../features/airflow/AirflowHeroKpiStrip';
import { AirflowExecutionTrendChart } from '../features/airflow/AirflowExecutionTrendChart';
import { AirflowExecutionSettingsCard } from '../features/airflow/AirflowExecutionSettingsCard';
import { AirflowRecentWorkflowsTable } from '../features/airflow/AirflowRecentWorkflowsTable';
import { AirflowSystemStatusCard } from '../features/airflow/AirflowSystemStatusCard';
import {
  AirflowScheduleInterval,
  AirflowTimeWindow,
  AirflowWorkflowRun,
} from '../types/airflow.types';
import {
  defaultAirflowExecutionSettings,
  defaultAirflowSystemStatus,
  mockAirflowExecutionTrend,
  mockAirflowKpis,
  mockRecentWorkflows,
} from '../mock/mockAirflowData';

export const AirflowManagementPage: React.FC = () => {
  const [timeWindow, setTimeWindow] = useState<AirflowTimeWindow>('24h');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [syncedTime, setSyncedTime] = useState<string>(
    new Date().toLocaleTimeString('en-US', { hour12: false })
  );

  const [settings, setSettings] = useState(defaultAirflowExecutionSettings);
  const [isTriggering, setIsTriggering] = useState<boolean>(false);
  const [workflows, setWorkflows] = useState<AirflowWorkflowRun[]>(mockRecentWorkflows);
  const [notification, setNotification] = useState<{
    type: 'success' | 'info';
    message: string;
  } | null>(null);

  const currentKpis = mockAirflowKpis[timeWindow];
  const currentTrend = mockAirflowExecutionTrend[timeWindow];

  const handleRefresh = () => {
    setIsRefreshing(true);
    setTimeout(() => {
      setIsRefreshing(false);
      setSyncedTime(new Date().toLocaleTimeString('en-US', { hour12: false }));
    }, 600);
  };

  const handleApplySettings = (interval: AirflowScheduleInterval, batchSize: number) => {
    // Calculate new simulated Next Run time based on interval
    const now = new Date();
    let addMinutes = 60;
    if (interval === '15m') addMinutes = 15;
    else if (interval === '30m') addMinutes = 30;
    else if (interval === '1h') addMinutes = 60;
    else if (interval === '2h') addMinutes = 120;
    else if (interval === '6h') addMinutes = 360;
    else if (interval === '12h') addMinutes = 720;
    else if (interval === '24h') addMinutes = 1440;

    const nextDate = new Date(now.getTime() + addMinutes * 60000);
    const nextFormatted = nextDate.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    });

    setSettings({
      scheduleInterval: interval,
      batchSize: batchSize,
      nextRun: nextFormatted,
    });

    setNotification({
      type: 'success',
      message: `DAG schedule updated to every ${interval} with ${batchSize} papers/run. Next run: ${nextFormatted}`,
    });

    setTimeout(() => setNotification(null), 4000);
  };

  const handleTriggerRunNow = () => {
    setIsTriggering(true);
    setNotification({
      type: 'info',
      message: `Triggering immediate execution on Local M3 (Node A) -> Node B MinIO (${settings.batchSize} papers)...`,
    });

    setTimeout(() => {
      setIsTriggering(false);
      const newRun: AirflowWorkflowRun = {
        id: `run-manual-${Date.now()}`,
        workflowName: 'arxiv_raw_ingestion_pipeline',
        description: 'Manual operator trigger on Node A (Local M3)',
        lastRun: 'Just now',
        status: 'Success',
        duration: '1m 15s',
        parameters: {
          batchSize: settings.batchSize,
          interval: 'manual',
          targetHost: 'Node A (Local M3)',
          targetBucket: 'raw-arxiv-pdfs (Node B: 100.124.35.38)',
          workerName: 'LocalExecutor-manual',
        },
        tasks: [
          {
            id: `task-m-1`,
            taskName: 'api_connectivity_health_check',
            stationRole: 'Station 1: API Gateway Health',
            status: 'Success',
            duration: '110ms',
            details: 'Export Atom feed healthy (200 OK)',
          },
          {
            id: `task-m-2`,
            taskName: 'atom_feed_metadata_discovery',
            stationRole: 'Station 2: Discovery Feed Query',
            status: 'Success',
            duration: '1.2s',
            details: `Identified ${settings.batchSize} papers from computer science feeds`,
          },
          {
            id: `task-m-3`,
            taskName: 'polite_pdf_binary_download',
            stationRole: 'Station 2: Polite PDF Ingestion',
            status: 'Success',
            duration: '45s',
            details: `Streamed ${settings.batchSize} preprints with polite backoff`,
          },
          {
            id: `task-m-4`,
            taskName: 'quarantine_and_storage_commit',
            stationRole: 'Station 2: MinIO S3 Staging Commit',
            status: 'Success',
            duration: '28s',
            details: `Committed ${settings.batchSize} PDFs to raw-arxiv-pdfs on Node B`,
          },
        ],
      };

      setWorkflows((prev) => [newRun, ...prev.slice(0, 4)]);
      setNotification({
        type: 'success',
        message: `Pipeline run completed successfully! Ingested ${settings.batchSize} preprints.`,
      });

      setTimeout(() => setNotification(null), 4000);
    }, 1500);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-border-subtle/60">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-surface-elevated border border-border-subtle flex items-center justify-center flex-shrink-0 shadow-sm">
            <AirflowPinwheelLogo className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-text-primary tracking-tight">
              Airflow Management
            </h1>
            <p className="text-xs text-text-muted">
              Monitor workflows and control execution schedule
            </p>
          </div>
        </div>

        {/* Top Controls: Time Window Filter & Refresh Button */}
        <div className="flex items-center gap-3">
          {/* Time Range Dropdown */}
          <div className="flex items-center justify-center gap-2 bg-surface-elevated border border-border-subtle rounded-lg px-3 py-1.5 text-xs text-text-primary font-medium">
            <Calendar className="w-3.5 h-3.5 text-text-muted" />
            <select
              value={timeWindow}
              onChange={(e) => setTimeWindow(e.target.value as AirflowTimeWindow)}
              className="bg-transparent border-none text-text-primary text-xs focus:outline-none cursor-pointer pr-1"
            >
              <option value="6h" className="bg-surface-elevated text-text-primary">
                Last 6 hours
              </option>
              <option value="24h" className="bg-surface-elevated text-text-primary">
                Last 24 hours
              </option>
              <option value="7d" className="bg-surface-elevated text-text-primary">
                Last 7 days
              </option>
              <option value="30d" className="bg-surface-elevated text-text-primary">
                Last 30 days
              </option>
            </select>
          </div>

          {/* Refresh Button */}
          <button
            type="button"
            onClick={handleRefresh}
            disabled={isRefreshing}
            className="p-2 rounded-lg bg-surface-elevated border border-border-subtle hover:bg-surface-elevated/80 text-text-muted hover:text-text-primary transition-colors disabled:opacity-50"
            title={`Last synced: ${syncedTime}`}
          >
            <RefreshCw
              className={`w-4 h-4 ${isRefreshing ? 'animate-spin text-accent-blue' : ''}`}
            />
          </button>
        </div>
      </div>

      {/* Dynamic Toast / Feedback Banner */}
      {notification && (
        <div
          className={`p-3 rounded-lg border text-xs font-mono flex items-center gap-2 transition-all animate-in fade-in slide-in-from-top-1 ${
            notification.type === 'success'
              ? 'bg-accent-green/10 border-accent-green/30 text-accent-green'
              : 'bg-accent-blue/10 border-accent-blue/30 text-accent-blue'
          }`}
        >
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{notification.message}</span>
        </div>
      )}

      {/* SECTION 1: Top KPI Hero Strip */}
      <AirflowHeroKpiStrip metrics={currentKpis} />

      {/* SECTION 2: Execution Trend & Execution Settings (Middle Row) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <AirflowExecutionTrendChart data={currentTrend} />
        </div>
        <div className="lg:col-span-4">
          <AirflowExecutionSettingsCard
            currentInterval={settings.scheduleInterval}
            currentBatchSize={settings.batchSize}
            nextRunTime={settings.nextRun}
            onApplySettings={handleApplySettings}
            onTriggerRunNow={handleTriggerRunNow}
            isTriggering={isTriggering}
          />
        </div>
      </div>

      {/* SECTION 3: Recent Workflows Table & Airflow System Status (Bottom Row) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <AirflowRecentWorkflowsTable workflows={workflows} />
        </div>
        <div className="lg:col-span-4">
          <AirflowSystemStatusCard status={defaultAirflowSystemStatus} />
        </div>
      </div>
    </div>
  );
};

export default AirflowManagementPage;
