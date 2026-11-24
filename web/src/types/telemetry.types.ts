import { StorageCapacityData } from './storage.types';
import { NodeHealthDetail } from './nodeHealth.types';

export interface StorageGrowthPoint {
  time: string;
  rawPdfGb: number;
  parquetMb: number;
  vectorsMb: number;
  totalGb: number;
}

export interface TelemetrySnapshot {
  timestamp: string;
  globalStatus: 'HEALTHY' | 'WARNING' | 'CRITICAL';
  storage: StorageCapacityData;
  nodes: NodeHealthDetail[];
  growthHistory: StorageGrowthPoint[];
  activeWarningMessage?: string;
}
