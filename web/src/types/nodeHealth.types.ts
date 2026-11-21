export interface ServiceHealth {
  name: string;
  port: number;
  protocol: 'HTTP' | 'TCP' | 'SQL' | 'S3';
  status: 'UP' | 'DEGRADED' | 'DOWN';
  latencyMs: number;
  details?: string;
}

export interface NodeHealthDetail {
  id: string;
  name: string;
  host: string;
  role: string;
  os: string;
  hardware: string;
  pingMs: number;
  status: 'HEALTHY' | 'DEGRADED' | 'OFFLINE';
  services: ServiceHealth[];
  metrics: {
    cpuPct?: number;
    memoryMb?: number;
    connectionsCount?: number;
    vramMb?: number;
  };
}
