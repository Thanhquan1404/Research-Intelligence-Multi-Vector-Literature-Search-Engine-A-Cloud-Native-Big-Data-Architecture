import React, { useState } from 'react';
import {
  RefreshCw,
  Calendar,
  CheckCircle2,
  AlertCircle,
  AlertTriangle,
  DatabaseZap,
} from 'lucide-react';
import { useIngestionWorker } from '../hooks/useIngestionWorker';
import { WorkerApiContractError } from '../api/ingestionWorkerApiClient';
import {
  WorkerSettingsUpdatePayload,
  WorkerTimeWindow,
} from '../types/ingestionWorker.types';
import { IngestionHeroKpiStrip } from '../features/ingestion/IngestionHeroKpiStrip';
import { IngestionExecutionTrendChart } from '../features/ingestion/IngestionExecutionTrendChart';
import { IngestionExecutionSettingsCard } from '../features/ingestion/IngestionExecutionSettingsCard';
import { IngestionRecentRunsTable } from '../features/ingestion/IngestionRecentRunsTable';
import { IngestionPipelineReadinessCard } from '../features/ingestion/IngestionPipelineReadinessCard';

export const DataIngestionManagementPage: React.FC = () => {
  const [timeWindow, setTimeWindow] = useState<WorkerTimeWindow>('24h');
  const [isTriggering, setIsTriggering] = useState<boolean>(false);
  const [toast, setToast] = useState<{
    type: 'success' | 'info' | 'error';
    message: string;
  } | null>(null);

  const {
    status,
    overview,
    runs,
    settings,
    connectionStatus,
    lastSyncedAt,
    isFetching,
    errorMessage,
    refresh,
    applySettings,
    resetSettingsToEnv,
    triggerRunNow,
    pauseWorker,
    resumeWorker,
  } = useIngestionWorker(timeWindow, 5000);

  const isOffline = connectionStatus === 'OFFLINE';
  const failedStages =
    status?.readiness.stages.filter((stage) => stage.status === 'DOWN') ?? [];

  const showToast = (type: 'success' | 'info' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 6000);
  };

  const handleApplySettings = async (payload: WorkerSettingsUpdatePayload) => {
    try {
      const updated = await applySettings(payload);
      showToast(
        'success',
        `Saved to data/worker/worker_settings.json: loop=${updated.loopIntervalSeconds}s, papers=${updated.paperLimit}, categories=[${updated.categories.join(', ')}].`
      );
    } catch (err) {
      showToast(
        'error',
        `Settings update rejected: ${err instanceof Error ? err.message : String(err)}`
      );
    }
  };

  const handleResetSettings = async () => {
    try {
      const reset = await resetSettingsToEnv();
      showToast(
        'info',
        `Reset settings to initial .env defaults: loop=${reset.loopIntervalSeconds}s, papers=${reset.paperLimit}.`
      );
    } catch (err) {
      showToast(
        'error',
        `Failed to reset settings: ${err instanceof Error ? err.message : String(err)}`
      );
    }
  };

  const handleTriggerRunNow = async () => {
    setIsTriggering(true);
    try {
      const res = await triggerRunNow();
      showToast(
        'success',
        `Immediate ingestion cycle queued on standalone worker (command_id=${res.commandId}).`
      );
    } catch (err) {
      if (err instanceof WorkerApiContractError) {
        const stagesSummary =
          err.failedStages.length > 0
            ? ` Failed stages: ${err.failedStages
                .map((s) => `${s.stageId} (${s.errorCode || 'DOWN'})`)
                .join(', ')}.`
            : '';
        showToast('error', `[HTTP ${err.statusCode}] ${err.message}${stagesSummary}`);
      } else {
        showToast(
          'error',
          `Trigger failed: ${err instanceof Error ? err.message : String(err)}`
        );
      }
    } finally {
      setIsTriggering(false);
    }
  };

  const handlePauseResume = async (pause: boolean) => {
    try {
      if (pause) {
        await pauseWorker();
        showToast('info', 'Pause command queued for standalone worker.');
      } else {
        await resumeWorker();
        showToast('success', 'Resume command queued for standalone worker.');
      }
    } catch (err) {
      showToast(
        'error',
        `Worker control failed: ${err instanceof Error ? err.message : String(err)}`
      );
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-border-subtle/60">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
            <DatabaseZap className="w-5 h-5 text-accent-blue" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-text-primary tracking-tight">
              Data Ingestion Management
            </h1>
            <p className="text-xs text-text-muted">
              Standalone Managed Worker Control, .env Schedule Settings &amp; Fail-Closed 5-Stage Gate
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`px-2.5 py-1 rounded-md text-[11px] font-mono font-semibold border ${
              connectionStatus === 'CONNECTED'
                ? 'bg-accent-green/15 text-accent-green border-accent-green/30'
                : connectionStatus === 'DEGRADED'
                ? 'bg-accent-amber/15 text-accent-amber border-accent-amber/30'
                : 'bg-accent-red/15 text-accent-red border-accent-red/30'
            }`}
          >
            {connectionStatus}
          </span>

          <div className="flex items-center gap-2 bg-surface-elevated border border-border-subtle rounded-lg px-3 py-1.5 text-xs text-text-primary font-medium">
            <Calendar className="w-3.5 h-3.5 text-text-muted" />
            <select
              value={timeWindow}
              onChange={(e) => setTimeWindow(e.target.value as WorkerTimeWindow)}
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

          {/* <button
            type="button"
            onClick={refresh}
            disabled={isFetching}
            className="p-2 rounded-lg bg-surface-elevated border border-border-subtle hover:bg-surface-elevated/80 text-text-muted hover:text-text-primary transition-colors disabled:opacity-50"
            title={lastSyncedAt ? `Last synced: ${lastSyncedAt}` : 'Refresh live telemetry'}
          >
            <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin text-accent-blue' : ''}`} />
          </button> */}
        </div>
      </div>

      {/* Persistent API Offline Banner (Zero-Fallback) */}
      {isOffline && (
        <div className="p-3.5 rounded-xl bg-accent-red/10 border border-accent-red/40 text-accent-red text-xs font-mono flex items-start gap-2.5">
          <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <div>
            <div className="font-bold">Backend API Unreachable — Zero-Fallback Mode Active</div>
            <div className="text-text-secondary mt-0.5">
              {errorMessage || 'Cannot reach /api/v1/worker/* endpoints.'} Start FastAPI via{' '}
              <code>python scripts/run_api.py</code>.
            </div>
          </div>
        </div>
      )}

      {/* Persistent Fail-Closed Stage Readiness / Worker Offline Notification */}
      {!isOffline && status && !status.canTrigger && (
        <div className="p-3.5 rounded-xl bg-accent-amber/10 border border-accent-amber/40 text-accent-amber text-xs font-mono flex items-start gap-2.5">
          <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <div className="space-y-1">
            <div className="font-bold">
              Pipeline Execution Locked (Fail-Closed Safety Gate)
            </div>
            <div className="text-text-primary">{status.triggerBlockReason}</div>
            {failedStages.length > 0 && (
              <div className="text-[11px] text-text-secondary">
                Failed stage(s):{' '}
                {failedStages
                  .map(
                    (s) =>
                      `${s.stageId} (${s.targetHost}${s.targetPort ? `:${s.targetPort}` : ''} — ${
                        s.errorCode || 'DOWN'
                      })`
                  )
                  .join(' • ')}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Action Toast Notification */}
      {toast && (
        <div
          className={`p-3 rounded-lg border text-xs font-mono flex items-center gap-2 ${
            toast.type === 'success'
              ? 'bg-accent-green/10 border-accent-green/30 text-accent-green'
              : toast.type === 'error'
              ? 'bg-accent-red/10 border-accent-red/30 text-accent-red'
              : 'bg-accent-blue/10 border-accent-blue/30 text-accent-blue'
          }`}
        >
          {toast.type === 'error' ? (
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          )}
          <span>{toast.message}</span>
        </div>
      )}

      {/* Section 1: Empirical KPI Strip */}
      <IngestionHeroKpiStrip kpis={overview?.kpis ?? null} />

      {/* Section 2: Trend Chart & Worker Settings */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <IngestionExecutionTrendChart data={overview?.trend ?? []} isOffline={isOffline} />
        </div>
        <div className="lg:col-span-4">
          <IngestionExecutionSettingsCard
            settings={settings}
            status={status}
            isOffline={isOffline}
            isTriggering={isTriggering}
            onApplySettings={handleApplySettings}
            onResetSettings={handleResetSettings}
            onTriggerRunNow={handleTriggerRunNow}
            onPauseResume={handlePauseResume}
          />
        </div>
      </div>

      {/* Section 3: Recent Runs & 5-Stage Pipeline Readiness */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <IngestionRecentRunsTable runs={runs} isOffline={isOffline} />
        </div>
        <div className="lg:col-span-4">
          <IngestionPipelineReadinessCard status={status} isOffline={isOffline} />
        </div>
      </div>
    </div>
  );
};

export default DataIngestionManagementPage;
