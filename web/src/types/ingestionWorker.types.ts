/**
 * Strict TypeScript domain contracts for the Data Ingestion Management subsystem.
 * Aligns 1-to-1 with /api/v1/worker/* (Zero-Fallback Policy: nullable unmeasured metrics).
 */

export type WorkerTimeWindow = '6h' | '24h' | '7d' | '30d';

export type WorkerConnectionStatus = 'CONNECTING' | 'CONNECTED' | 'DEGRADED' | 'OFFLINE';

export type StageProbeStatus = 'UP' | 'DOWN' | 'SKIPPED';

export type WorkerLifecycleStatus =
  | 'IDLE'
  | 'RUNNING'
  | 'PAUSED'
  | 'BLOCKED'
  | 'OFFLINE'
  | 'ERROR';

export interface WorkerStageStatus {
  stageId: string;
  targetHost: string;
  targetPort: number | null;
  status: StageProbeStatus;
  latencyMs: number | null;
  errorCode: string | null;
  errorMessage: string | null;
  checkedAtUtc: string;
}

export interface WorkerPipelineReadiness {
  isReady: boolean;
  checkedAtUtc: string;
  failedStageIds: string[];
  stages: WorkerStageStatus[];
}

export interface WorkerRuntimeStatus {
  workerOnline: boolean;
  pid: number | null;
  lifecycleStatus: WorkerLifecycleStatus;
  activeCycleId: string | null;
  startedAtUtc: string | null;
  heartbeatAtUtc: string | null;
  lastRunAtUtc: string | null;
  nextScheduledRunAtUtc: string | null;
  totalCyclesCompleted: number;
  consecutiveFailures: number;
  blockedReason: string | null;
}

export interface WorkerStatusSnapshot {
  runtime: WorkerRuntimeStatus;
  readiness: WorkerPipelineReadiness;
  canTrigger: boolean;
  triggerBlockReason: string | null;
}

export interface WorkerKpiAggregates {
  totalCycles: number;
  successCycles: number;
  failedCycles: number;
  blockedCycles: number;
  successRatePct: number | null;
  avgDurationSeconds: number | null;
  totalPapersDiscovered: number;
  totalPapersDownloaded: number;
  totalPapersStructured: number;
  totalPapersVectorized: number;
}

export interface WorkerTrendPoint {
  timestampUtc: string;
  displayTime: string;
  success: number;
  failed: number;
  blocked: number;
}

export interface WorkerOverviewData {
  timeWindow: WorkerTimeWindow;
  kpis: WorkerKpiAggregates;
  trend: WorkerTrendPoint[];
}

export interface WorkerStationRecord {
  stationId: string;
  status: string;
  durationSeconds: number | null;
  itemsProcessed: number | null;
  errorMessage: string | null;
}

export interface WorkerCycleRun {
  cycleId: string;
  triggerSource: string;
  status: 'SUCCESS' | 'FAILED' | 'BLOCKED' | 'RUNNING' | string;
  startedAtUtc: string;
  finishedAtUtc: string | null;
  durationSeconds: number | null;
  paperLimitRequested: number;
  categories: string[];
  discoveredCount: number;
  downloadedCount: number;
  structuredCount: number;
  vectorizedCount: number;
  errorMessage: string | null;
  failedStageIds: string[];
  stations: WorkerStationRecord[];
}

export interface WorkerExecutionSettings {
  loopIntervalSeconds: number;
  paperLimit: number;
  categories: string[];
  forceDownload: boolean;
  runVectorization: boolean;
  updatedAtUtc: string;
  configSource: 'env' | 'runtime_override' | string;
}

export interface WorkerSettingsUpdatePayload {
  loopIntervalSeconds: number;
  paperLimit: number;
  categories?: string[];
  forceDownload?: boolean;
  runVectorization?: boolean;
}

export interface WorkerCommandResponse {
  accepted: boolean;
  commandId: string | null;
  action: string;
  workerOnline: boolean;
  rejectionCode: string | null;
  failedStages: WorkerStageStatus[];
}
