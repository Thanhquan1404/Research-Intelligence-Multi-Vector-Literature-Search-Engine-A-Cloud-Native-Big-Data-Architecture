export type ConnectionStatus = 'CONNECTED' | 'DEGRADED' | 'DISCONNECTED';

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
  label: string;
  lastHeartbeat: string;
  note?: string;
  isSimulated?: boolean;
  probeMethod: 'HTTP GET' | 'REST Health Probe' | 'WebSocket Ping/Pong' | 'S3 HeadBucket API' | 'PgBouncer SHOW POOLS' | 'TCP Ping' | 'Socket Handshake';
  details?: string;
  lineStyle?: 'dashed' | 'solid';
  isInterMachine?: boolean;
  showDiagramLabel?: boolean;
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
