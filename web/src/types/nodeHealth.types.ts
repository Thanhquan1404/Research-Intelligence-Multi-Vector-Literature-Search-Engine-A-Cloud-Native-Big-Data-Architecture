/**
 * Node Health and Tailscale Mesh Telemetry Types.
 * Strictly adheres to Zero-Fallback: unmeasured metrics and offline latencies are nullable.
 */

export interface ServiceHealth {
  name: string;
  port: number;
  protocol: 'HTTP' | 'TCP' | 'SQL' | 'S3' | string;
  status: 'UP' | 'DEGRADED' | 'DOWN' | string;
  latencyMs?: number | null;
  details?: string | null;
}

export interface NodeHostMetrics {
  cpuPct?: number | null;
  memoryMb?: number | null;
  connectionsCount?: number | null;
  vramMb?: number | null;
}

export interface NodeHealthDetail {
  id: string;
  name: string;
  host: string;
  role: string;
  os?: string | null;
  hardware?: string | null;
  pingMs?: number | null;
  status: 'HEALTHY' | 'DEGRADED' | 'OFFLINE' | string;
  services: ServiceHealth[];
  metrics: NodeHostMetrics;
}

export interface MeshLinkItem {
  source_node: string;
  destination_target: string;
  transport_layer: string;
  ping_ms?: number | null;
  packet_loss_pct?: number | null;
  route_link: string;
  is_empirically_measured: boolean;
}

export interface MeshLatencyMatrixData {
  mtu: number;
  links: MeshLinkItem[];
}

export interface NodeHealthOverviewPayload {
  total_nodes: number;
  healthy_nodes: number;
  nodes: NodeHealthDetail[];
}

export interface NodeHealthApiResponseEnvelope<T> {
  status_code: number;
  success: boolean;
  message: string;
  data: T;
  timestamp: string;
  correlation_id?: string | null;
}
