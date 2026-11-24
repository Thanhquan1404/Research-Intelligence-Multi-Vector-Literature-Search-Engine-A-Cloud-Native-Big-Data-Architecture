/**
 * TypeScript domain type definitions for the Airflow Management subsystem.
 */

export type AirflowTimeWindow = '6h' | '24h' | '7d' | '30d';

export type AirflowScheduleInterval =
  | '15m'
  | '30m'
  | '1h'
  | '2h'
  | '6h'
  | '12h'
  | '24h';

export interface AirflowKpiMetrics {
  totalWorkflows: number;
  workflowsDelta: string;
  workflowsTrend: number[];
  successRatePct: number;
  successRateDelta: string;
  successRateTrend: number[];
  avgDurationMin: number;
  avgDurationDelta: string;
  avgDurationTrend: number[];
  failuresCount: number;
  failuresDelta: string;
  failuresTrend: number[];
}

export interface AirflowTrendPoint {
  timestamp: string;
  displayTime: string;
  success: number;
  failed: number;
  running: number;
}

export interface AirflowTaskInstance {
  id: string;
  taskName: string;
  stationRole: string;
  status: 'Success' | 'Running' | 'Failed' | 'Queued';
  duration: string;
  details?: string;
}

export interface AirflowWorkflowRunParameters {
  batchSize: number;
  interval: string;
  targetHost: string;
  targetBucket: string;
  workerName: string;
  categoryFilter?: string;
}

export interface AirflowWorkflowRun {
  id: string;
  workflowName: string;
  description: string;
  lastRun: string;
  status: 'Success' | 'Running' | 'Failed';
  duration: string;
  parameters: AirflowWorkflowRunParameters;
  tasks: AirflowTaskInstance[];
}

export interface AirflowExecutionSettings {
  scheduleInterval: AirflowScheduleInterval;
  batchSize: number;
  nextRun: string;
  categoryFilter?: string;
}

export interface AirflowSystemStatus {
  schedulerStatus: 'Running' | 'Degraded' | 'Offline';
  databaseStatus: 'Connected' | 'Disconnected';
  databaseHost: string;
  databasePort: number;
  executorType: string;
  executorHost: string;
  latestHeartbeat: string;
  clusterTargetNode: string;
}
