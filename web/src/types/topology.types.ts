export type ConnectionStatus = 'CONNECTED' | 'DEGRADED' | 'DISCONNECTED';

export interface DynamicConnectionItem {
  id: string;
  status: ConnectionStatus;
  latency_ms: number | null;
  last_heartbeat: string;
  is_active: boolean;
}

export interface TopologySummaryData {
  total_connections: number;
  connected_count: number;
  degraded_count: number;
  disconnected_count: number;
  global_avg_latency_ms: number | null;
}

export interface ConnectionTelemetryMetrics {
  round_trip_min_ms: number | null;
  round_trip_max_ms: number | null;
  active_socket_fd: number | null;
  wireguard_endpoint: string | null;
}

export interface ConnectionInspectorDetailData {
  connection_id: string;
  status: ConnectionStatus;
  latency_ms: number | null;
  jitter_ms: number | null;
  packet_loss_pct: number;
  last_successful_handshake: string | null;
  consecutive_failures: number;
  diagnostic_status: string;
  error_detail: string | null;
  telemetry_metrics: ConnectionTelemetryMetrics | null;
}

export interface TopologyConnection {
  id: string;
  index: number;
  sourceAnchor: string;
  destinationAnchor: string;
  sourceName: string;
  destinationName: string;
  sourceHost: string;
  destinationHost: string;
  protocol: 'HTTP' | 'REST' | 'WS' | 'S3' | 'SQL' | 'TCP';
  port?: number;
  status: ConnectionStatus;
  latencyMs?: number;
  label?: string;
  note?: string;
  lastHeartbeat: string;
  probeMethod: string;
  details?: string;
  lineStyle?: 'dashed' | 'solid';
  isInterMachine?: boolean;
  showDiagramLabel?: boolean;
  isSimulated?: boolean;
  sourceAttachment?: 'top' | 'bottom' | 'left' | 'right';
  destAttachment?: 'top' | 'bottom' | 'left' | 'right';
}

export interface NodeServiceItem {
  id: string;
  name: string;
  port?: number;
  protocol?: string;
  status: 'UP' | 'DEGRADED' | 'DOWN';
  tag?: string;
  bullets?: string[];
  anchorIn?: string;
  anchorOut?: string;
}

export interface TopologyContainerNode {
  id: string;
  title: string;
  subtitle?: string;
  osBadge?: string;
  status: 'HEALTHY' | 'DEGRADED' | 'OFFLINE';
  iconType: 'client' | 'apple' | 'linux' | 'windows';
  services: NodeServiceItem[];
}
