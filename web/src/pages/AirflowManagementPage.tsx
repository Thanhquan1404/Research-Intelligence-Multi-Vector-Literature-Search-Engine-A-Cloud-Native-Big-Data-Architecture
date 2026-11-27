import React, { useState, useEffect, useCallback } from 'react';
import { RefreshCw, Calendar, CheckCircle2, AlertCircle } from 'lucide-react';
import { AirflowPinwheelLogo } from '../features/airflow/AirflowPinwheelLogo';
import { AirflowHeroKpiStrip } from '../features/airflow/AirflowHeroKpiStrip';
import { AirflowExecutionTrendChart } from '../features/airflow/AirflowExecutionTrendChart';
import { AirflowExecutionSettingsCard } from '../features/airflow/AirflowExecutionSettingsCard';
import { AirflowRecentWorkflowsTable } from '../features/airflow/AirflowRecentWorkflowsTable';
import { AirflowSystemStatusCard } from '../features/airflow/AirflowSystemStatusCard';
import {
  AirflowExecutionSettings,
  AirflowKpiMetrics,
  AirflowScheduleInterval,
  AirflowSystemStatus,
  AirflowTimeWindow,
  AirflowTrendPoint,
  AirflowWorkflowRun,
} from '../types/airflow.types';
import {
  defaultAirflowExecutionSettings,
  defaultAirflowSystemStatus,
  mockAirflowExecutionTrend,
  mockAirflowKpis,
  mockRecentWorkflows,
} from '../mock/mockAirflowData';
import { airflowApiClient } from '../api/airflowApiClient';

export const AirflowManagementPage: React.FC = () => {
  const [timeWindow, setTimeWindow] = useState<AirflowTimeWindow>('24h');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [syncedTime, setSyncedTime] = useState<string>(
    new Date().toLocaleTimeString('en-US', { hour12: false })
  );

  const [settings, setSettings] = useState<AirflowExecutionSettings>(
    defaultAirflowExecutionSettings
  );
  const [systemStatus, setSystemStatus] = useState<AirflowSystemStatus>(
    defaultAirflowSystemStatus
  );
  const [kpis, setKpis] = useState<AirflowKpiMetrics>(mockAirflowKpis['24h']);
  const [trend, setTrend] = useState<AirflowTrendPoint[]>(mockAirflowExecutionTrend['24h']);
  const [workflows, setWorkflows] = useState<AirflowWorkflowRun[]>(mockRecentWorkflows);

  const [isTriggering, setIsTriggering] = useState<boolean>(false);
  const [notification, setNotification] = useState<{
    type: 'success' | 'info' | 'error';
    message: string;
  } | null>(null);

  // Fetch live telemetry from FastAPI backend
  const fetchTelemetry = useCallback(async () => {
    try {
      const [liveStatus, liveOverview, liveRuns, liveSettings] = await Promise.all([
        airflowApiClient.getSystemStatus().catch(() => defaultAirflowSystemStatus),
        airflowApiClient.getOverview(timeWindow).catch(() => ({
          kpis: mockAirflowKpis[timeWindow],
          trend: mockAirflowExecutionTrend[timeWindow],
        })),
        airflowApiClient.getRecentRuns(15).catch(() => mockRecentWorkflows),
        airflowApiClient.getSettings().catch(() => defaultAirflowExecutionSettings),
      ]);

      setSystemStatus(liveStatus);
      if (liveOverview.kpis) setKpis(liveOverview.kpis);
      if (liveOverview.trend) setTrend(liveOverview.trend);
      if (liveRuns && liveRuns.length > 0) setWorkflows(liveRuns);
      if (liveSettings) setSettings(liveSettings);

      setSyncedTime(new Date().toLocaleTimeString('en-US', { hour12: false }));
    } catch (err) {
      console.error('Failed to fetch live Airflow telemetry:', err);
    }
  }, [timeWindow]);

  useEffect(() => {
    fetchTelemetry();
  }, [fetchTelemetry]);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    await fetchTelemetry();
    setIsRefreshing(false);
  };

  const handleApplySettings = async (interval: AirflowScheduleInterval, batchSize: number) => {
    try {
      const updated = await airflowApiClient.updateSettings(interval, batchSize);
      setSettings(updated);

      setNotification({
        type: 'success',
        message: `Pipeline settings updated to every ${interval} with ${batchSize} papers/run. Next run: ${updated.nextRun}`,
      });
    } catch (err) {
      setNotification({
        type: 'error',
        message: `Failed to update settings: ${err instanceof Error ? err.message : String(err)}`,
      });
    }

    setTimeout(() => setNotification(null), 5000);
  };

  const handleTriggerRunNow = async () => {
    setIsTriggering(true);
    setNotification({
      type: 'info',
      message: `Triggering immediate execution on Local M3 (Node A) -> Node B MinIO (${settings.batchSize} papers)...`,
    });

    try {
      const runId = await airflowApiClient.triggerRun(settings.batchSize, ['cs.AI']);
      setNotification({
        type: 'success',
        message: `Execution successfully triggered! Run ID: ${runId}`,
      });
      // Refresh runs list immediately
      await fetchTelemetry();
    } catch (err) {
      setNotification({
        type: 'error',
        message: `Trigger failed: ${err instanceof Error ? err.message : String(err)}`,
      });
    } finally {
      setIsTriggering(false);
      setTimeout(() => setNotification(null), 5000);
    }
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
              Monitor workflows and control execution schedule on Node A (M3 Host)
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
              : notification.type === 'error'
              ? 'bg-accent-red/10 border-accent-red/30 text-accent-red'
              : 'bg-accent-blue/10 border-accent-blue/30 text-accent-blue'
          }`}
        >
          {notification.type === 'error' ? (
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          )}
          <span>{notification.message}</span>
        </div>
      )}

      {/* SECTION 1: Top KPI Hero Strip */}
      <AirflowHeroKpiStrip metrics={kpis} />

      {/* SECTION 2: Execution Trend & Execution Settings (Middle Row) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <AirflowExecutionTrendChart data={trend} />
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
          <AirflowSystemStatusCard status={systemStatus} />
        </div>
      </div>
    </div>
  );
};

export default AirflowManagementPage;
