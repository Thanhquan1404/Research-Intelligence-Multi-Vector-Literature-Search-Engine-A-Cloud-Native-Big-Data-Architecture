/**
 * Zero-Fallback REST API client for /api/v1/worker/* endpoints.
 * Throws structured WorkerApiContractError on HTTP 503/409/422/500 or network failure.
 * Never returns synthetic or mock fallback payloads.
 */

import {
  StageProbeStatus,
  WorkerCommandResponse,
  WorkerCycleRun,
  WorkerExecutionSettings,
  WorkerLifecycleStatus,
  WorkerOverviewData,
  WorkerSettingsUpdatePayload,
  WorkerStageStatus,
  WorkerStatusSnapshot,
  WorkerTimeWindow,
} from '../types/ingestionWorker.types';

interface ApiResponseEnvelope<T> {
  status_code: number;
  success: boolean;
  message: string;
  data: T;
  timestamp: string;
  correlation_id?: string | null;
}

interface RawStageStatus {
  stage_id: string;
  target_host: string;
  target_port: number | null;
  status: string;
  latency_ms: number | null;
  error_code: string | null;
  error_message: string | null;
  checked_at_utc: string;
}

interface RawWorkerStatusData {
  runtime: {
    worker_online: boolean;
    pid: number | null;
    lifecycle_status: string;
    active_cycle_id: string | null;
    started_at_utc: string | null;
    heartbeat_at_utc: string | null;
    last_run_at_utc: string | null;
    next_scheduled_run_at_utc: string | null;
    total_cycles_completed: number;
    consecutive_failures: number;
    blocked_reason: string | null;
  };
  readiness: {
    is_ready: boolean;
    checked_at_utc: string;
    failed_stage_ids: string[];
    stages: RawStageStatus[];
  };
  can_trigger: boolean;
  trigger_block_reason: string | null;
}

interface RawWorkerOverviewData {
  time_window: string;
  kpis: {
    total_cycles: number;
    success_cycles: number;
    failed_cycles: number;
    blocked_cycles: number;
    success_rate_pct: number | null;
    avg_duration_seconds: number | null;
    total_papers_discovered: number;
    total_papers_downloaded: number;
    total_papers_structured: number;
    total_papers_vectorized: number;
  };
  trend: Array<{
    timestamp_utc: string;
    success: number;
    failed: number;
    blocked: number;
  }>;
}

interface RawWorkerRunsData {
  total_runs: number;
  runs: Array<{
    cycle_id: string;
    trigger_source: string;
    status: string;
    started_at_utc: string;
    finished_at_utc: string | null;
    duration_seconds: number | null;
    paper_limit_requested: number;
    categories: string[];
    discovered_count: number;
    downloaded_count: number;
    structured_count: number;
    vectorized_count: number;
    error_message: string | null;
    failed_stage_ids: string[];
    stations: Array<{
      station_id: string;
      status: string;
      duration_seconds: number | null;
      items_processed: number | null;
      error_message: string | null;
    }>;
  }>;
}

interface RawWorkerSettingsData {
  loop_interval_seconds: number;
  paper_limit: number;
  categories: string[];
  force_download: boolean;
  run_vectorization: boolean;
  updated_at_utc: string;
  config_source: string;
}

interface RawCommandData {
  accepted: boolean;
  command_id: string | null;
  action: string;
  worker_online: boolean;
  rejection_code: string | null;
  failed_stages: RawStageStatus[];
}

function mapStage(raw: RawStageStatus): WorkerStageStatus {
  return {
    stageId: raw.stage_id,
    targetHost: raw.target_host,
    targetPort: raw.target_port,
    status: raw.status as StageProbeStatus,
    latencyMs: raw.latency_ms,
    errorCode: raw.error_code,
    errorMessage: raw.error_message,
    checkedAtUtc: raw.checked_at_utc,
  };
}

export class WorkerApiContractError extends Error {
  public readonly statusCode: number;
  public readonly rejectionCode: string | null;
  public readonly failedStages: WorkerStageStatus[];

  constructor(
    message: string,
    statusCode: number,
    rejectionCode: string | null = null,
    failedStages: WorkerStageStatus[] = []
  ) {
    super(message);
    this.name = 'WorkerApiContractError';
    this.statusCode = statusCode;
    this.rejectionCode = rejectionCode;
    this.failedStages = failedStages;
  }
}

async function requestEnvelope<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(endpoint, {
    ...options,
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  let parsed: ApiResponseEnvelope<T> | null = null;
  try {
    parsed = (await res.json()) as ApiResponseEnvelope<T>;
  } catch {
    parsed = null;
  }

  if (!res.ok || !parsed || !parsed.success) {
    const rawData = parsed?.data as unknown as Partial<RawCommandData> | undefined;
    const failedStages = Array.isArray(rawData?.failed_stages)
      ? rawData.failed_stages.map(mapStage)
      : [];
    const rejectionCode = rawData?.rejection_code ?? null;
    const message =
      parsed?.message || `HTTP ${res.status} error returned from ${endpoint}`;
    throw new WorkerApiContractError(message, res.status, rejectionCode, failedStages);
  }

  return parsed.data;
}

function formatTrendLabel(isoTimestamp: string, window: WorkerTimeWindow): string {
  const dt = new Date(isoTimestamp);
  if (Number.isNaN(dt.getTime())) return isoTimestamp;
  if (window === '6h' || window === '24h') {
    return dt.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });
  }
  return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

export const ingestionWorkerApiClient = {
  async getStatus(): Promise<WorkerStatusSnapshot> {
    const raw = await requestEnvelope<RawWorkerStatusData>('/api/v1/worker/status');
    return {
      runtime: {
        workerOnline: raw.runtime.worker_online,
        pid: raw.runtime.pid,
        lifecycleStatus: raw.runtime.lifecycle_status as WorkerLifecycleStatus,
        activeCycleId: raw.runtime.active_cycle_id,
        startedAtUtc: raw.runtime.started_at_utc,
        heartbeatAtUtc: raw.runtime.heartbeat_at_utc,
        lastRunAtUtc: raw.runtime.last_run_at_utc,
        nextScheduledRunAtUtc: raw.runtime.next_scheduled_run_at_utc,
        totalCyclesCompleted: raw.runtime.total_cycles_completed,
        consecutiveFailures: raw.runtime.consecutive_failures,
        blockedReason: raw.runtime.blocked_reason,
      },
      readiness: {
        isReady: raw.readiness.is_ready,
        checkedAtUtc: raw.readiness.checked_at_utc,
        failedStageIds: raw.readiness.failed_stage_ids || [],
        stages: (raw.readiness.stages || []).map(mapStage),
      },
      canTrigger: raw.can_trigger,
      triggerBlockReason: raw.trigger_block_reason,
    };
  },

  async getOverview(window: WorkerTimeWindow = '24h'): Promise<WorkerOverviewData> {
    const raw = await requestEnvelope<RawWorkerOverviewData>(
      `/api/v1/worker/overview?window=${window}`
    );
    return {
      timeWindow: (raw.time_window as WorkerTimeWindow) || window,
      kpis: {
        totalCycles: raw.kpis.total_cycles,
        successCycles: raw.kpis.success_cycles,
        failedCycles: raw.kpis.failed_cycles,
        blockedCycles: raw.kpis.blocked_cycles,
        successRatePct: raw.kpis.success_rate_pct,
        avgDurationSeconds: raw.kpis.avg_duration_seconds,
        totalPapersDiscovered: raw.kpis.total_papers_discovered,
        totalPapersDownloaded: raw.kpis.total_papers_downloaded,
        totalPapersStructured: raw.kpis.total_papers_structured,
        totalPapersVectorized: raw.kpis.total_papers_vectorized,
      },
      trend: (raw.trend || []).map((pt) => ({
        timestampUtc: pt.timestamp_utc,
        displayTime: formatTrendLabel(pt.timestamp_utc, window),
        success: pt.success,
        failed: pt.failed,
        blocked: pt.blocked,
      })),
    };
  },

  async getRecentRuns(limit: number = 15): Promise<WorkerCycleRun[]> {
    const raw = await requestEnvelope<RawWorkerRunsData>(`/api/v1/worker/runs?limit=${limit}`);
    return (raw.runs || []).map((r) => ({
      cycleId: r.cycle_id,
      triggerSource: r.trigger_source,
      status: r.status,
      startedAtUtc: r.started_at_utc,
      finishedAtUtc: r.finished_at_utc,
      durationSeconds: r.duration_seconds,
      paperLimitRequested: r.paper_limit_requested,
      categories: r.categories || [],
      discoveredCount: r.discovered_count,
      downloadedCount: r.downloaded_count,
      structuredCount: r.structured_count,
      vectorizedCount: r.vectorized_count,
      errorMessage: r.error_message,
      failedStageIds: r.failed_stage_ids || [],
      stations: (r.stations || []).map((s) => ({
        stationId: s.station_id,
        status: s.status,
        durationSeconds: s.duration_seconds,
        itemsProcessed: s.items_processed,
        errorMessage: s.error_message,
      })),
    }));
  },

  async getSettings(): Promise<WorkerExecutionSettings> {
    const raw = await requestEnvelope<RawWorkerSettingsData>('/api/v1/worker/settings');
    return {
      loopIntervalSeconds: raw.loop_interval_seconds,
      paperLimit: raw.paper_limit,
      categories: raw.categories || [],
      forceDownload: raw.force_download,
      runVectorization: raw.run_vectorization,
      updatedAtUtc: raw.updated_at_utc,
      configSource: raw.config_source,
    };
  },

  async updateSettings(
    payload: WorkerSettingsUpdatePayload
  ): Promise<WorkerExecutionSettings> {
    const raw = await requestEnvelope<RawWorkerSettingsData>('/api/v1/worker/settings', {
      method: 'PUT',
      body: JSON.stringify({
        loop_interval_seconds: payload.loopIntervalSeconds,
        paper_limit: payload.paperLimit,
        categories: payload.categories,
        force_download: payload.forceDownload,
        run_vectorization: payload.runVectorization,
      }),
    });
    return {
      loopIntervalSeconds: raw.loop_interval_seconds,
      paperLimit: raw.paper_limit,
      categories: raw.categories || [],
      forceDownload: raw.force_download,
      runVectorization: raw.run_vectorization,
      updatedAtUtc: raw.updated_at_utc,
      configSource: raw.config_source,
    };
  },

  async resetSettingsToEnv(): Promise<WorkerExecutionSettings> {
    const raw = await requestEnvelope<RawWorkerSettingsData>('/api/v1/worker/settings/reset', {
      method: 'POST',
    });
    return {
      loopIntervalSeconds: raw.loop_interval_seconds,
      paperLimit: raw.paper_limit,
      categories: raw.categories || [],
      forceDownload: raw.force_download,
      runVectorization: raw.run_vectorization,
      updatedAtUtc: raw.updated_at_utc,
      configSource: raw.config_source,
    };
  },

  async triggerRun(paperLimit?: number, categories?: string[]): Promise<WorkerCommandResponse> {
    const raw = await requestEnvelope<RawCommandData>('/api/v1/worker/trigger', {
      method: 'POST',
      body: JSON.stringify({
        paper_limit: paperLimit ?? null,
        categories: categories ?? null,
      }),
    });
    return {
      accepted: raw.accepted,
      commandId: raw.command_id,
      action: raw.action,
      workerOnline: raw.worker_online,
      rejectionCode: raw.rejection_code,
      failedStages: (raw.failed_stages || []).map(mapStage),
    };
  },

  async pauseWorker(): Promise<WorkerCommandResponse> {
    const raw = await requestEnvelope<RawCommandData>('/api/v1/worker/pause', {
      method: 'POST',
    });
    return {
      accepted: raw.accepted,
      commandId: raw.command_id,
      action: raw.action,
      workerOnline: raw.worker_online,
      rejectionCode: raw.rejection_code,
      failedStages: (raw.failed_stages || []).map(mapStage),
    };
  },

  async resumeWorker(): Promise<WorkerCommandResponse> {
    const raw = await requestEnvelope<RawCommandData>('/api/v1/worker/resume', {
      method: 'POST',
    });
    return {
      accepted: raw.accepted,
      commandId: raw.command_id,
      action: raw.action,
      workerOnline: raw.worker_online,
      rejectionCode: raw.rejection_code,
      failedStages: (raw.failed_stages || []).map(mapStage),
    };
  },
};
