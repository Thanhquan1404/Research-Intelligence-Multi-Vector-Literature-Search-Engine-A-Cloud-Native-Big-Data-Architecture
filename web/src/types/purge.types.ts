export type PurgeTier = 'raw_pdfs' | 'parquet' | 'vectors' | 'local_staging' | 'all';

export interface PurgeTierInfo {
  tier: PurgeTier;
  title: string;
  scopeDescription: string;
  estimatedReclaimBytes: number;
  itemCount: number;
  safetyLevel: 'SAFE' | 'WARNING' | 'DESTRUCTIVE' | 'NUCLEAR';
  recommendationTag?: string;
}

export interface DryRunEstimate {
  tier: PurgeTier;
  reclaimableBytes: number;
  objectCount: number;
  headroomGainGb: number;
  estimatedDurationMs: number;
  affectedComponents: string[];
}

export interface PurgeExecutionResult {
  status: 'SUCCESS' | 'FAILED';
  tier: PurgeTier;
  bytesReclaimed: number;
  itemsDeleted: number;
  durationMs: number;
  timestamp: string;
}
