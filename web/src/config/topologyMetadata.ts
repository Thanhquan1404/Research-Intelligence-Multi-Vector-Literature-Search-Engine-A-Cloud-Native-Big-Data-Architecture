/**
 * Static metadata configuration for System Topology connection links.
 * Complies with Rule 8: UI owns stable labels, host addresses, protocols,
 * probe descriptions, and diagram attachment anchors.
 */

export interface ConnectionStaticMetadata {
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
  probeMethod: string;
  details: string;
  lineStyle: 'dashed' | 'solid';
  isInterMachine: boolean;
  sourceAttachment: 'top' | 'bottom' | 'left' | 'right';
  destAttachment: 'top' | 'bottom' | 'left' | 'right';
}

export const TOPOLOGY_CONNECTIONS_METADATA: ConnectionStaticMetadata[] = [
  {
    id: 'conn-1',
    index: 1,
    sourceAnchor: 'anchor-browser',
    destinationAnchor: 'anchor-nginx-in',
    sourceName: 'Browser',
    destinationName: 'Nginx Gateway',
    sourceHost: 'Client Machine',
    destinationHost: 'localhost:8080',
    protocol: 'HTTP',
    port: 8080,
    probeMethod: 'HTTP GET',
    details: 'Browser SPA static asset requests and proxy forward via Nginx ingress.',
    isInterMachine: false,
    lineStyle: 'solid',
    sourceAttachment: 'bottom',
    destAttachment: 'top',
  },
  {
    id: 'conn-2',
    index: 2,
    sourceAnchor: 'anchor-nginx-out',
    destinationAnchor: 'anchor-fastapi-in',
    sourceName: 'Nginx Gateway',
    destinationName: 'FastAPI ASGI',
    sourceHost: 'localhost:8080',
    destinationHost: 'localhost:8001',
    protocol: 'REST',
    port: 8001,
    probeMethod: 'REST Health Probe',
    details: 'Reverse proxy forward to Uvicorn ASGI MultiVectorSearch API.',
    isInterMachine: true,
    lineStyle: 'dashed',
    sourceAttachment: 'right',
    destAttachment: 'left',
  },
  {
    id: 'conn-3',
    index: 3,
    sourceAnchor: 'anchor-fastapi-bottom',
    destinationAnchor: 'anchor-app-section-in',
    sourceName: 'FastAPI ASGI',
    destinationName: 'Application Section',
    sourceHost: 'localhost:8001',
    destinationHost: 'Node A (Application Section)',
    protocol: 'TCP',
    port: 8000,
    probeMethod: 'Socket Handshake',
    details: 'Internal ASGI orchestration to Kafka event streaming and PySpark search pipeline.',
    isInterMachine: false,
    lineStyle: 'solid',
    sourceAttachment: 'bottom',
    destAttachment: 'top',
  },
  {
    id: 'conn-4',
    index: 4,
    sourceAnchor: 'anchor-app-minio',
    destinationAnchor: 'anchor-minio-in',
    sourceName: 'Application Section',
    destinationName: 'MinIO S3',
    sourceHost: 'Node A (Application Section)',
    destinationHost: '100.124.35.38:9000',
    protocol: 'S3',
    port: 9000,
    probeMethod: 'S3 HeadBucket API',
    details: 'Transient blob drop-and-burn and structured parquet lake access via MinIO SDK.',
    isInterMachine: true,
    lineStyle: 'dashed',
    sourceAttachment: 'right',
    destAttachment: 'left',
  },
  {
    id: 'conn-5',
    index: 5,
    sourceAnchor: 'anchor-app-pgbouncer',
    destinationAnchor: 'anchor-pgbouncer-in',
    sourceName: 'Application Section',
    destinationName: 'PgBouncer',
    sourceHost: 'Node A (Application Section)',
    destinationHost: '100.124.35.38:6432',
    protocol: 'SQL',
    port: 6432,
    probeMethod: 'PgBouncer SHOW POOLS',
    details: 'Transaction-pooled PostgreSQL queries to safeguard backend from connection exhaustion.',
    isInterMachine: true,
    lineStyle: 'dashed',
    sourceAttachment: 'right',
    destAttachment: 'left',
  },
  {
    id: 'conn-6',
    index: 6,
    sourceAnchor: 'anchor-pgbouncer-out',
    destinationAnchor: 'anchor-postgres-in',
    sourceName: 'PgBouncer',
    destinationName: 'PostgreSQL pgvector',
    sourceHost: '100.124.35.38:6432',
    destinationHost: '100.124.35.38:5432',
    protocol: 'TCP',
    port: 5432,
    probeMethod: 'Socket Handshake',
    details: 'Dedicated high-speed socket between PgBouncer pooler and PostgreSQL 17 backend.',
    isInterMachine: false,
    lineStyle: 'solid',
    sourceAttachment: 'right',
    destAttachment: 'left',
  },
  {
    id: 'conn-7',
    index: 7,
    sourceAnchor: 'anchor-app-specter',
    destinationAnchor: 'anchor-specter-in',
    sourceName: 'Application Section',
    destinationName: 'SPECTER2 TCP',
    sourceHost: 'Node A (Application Section)',
    destinationHost: '100.110.42.27:9555',
    protocol: 'TCP',
    port: 9555,
    probeMethod: 'TCP Ping',
    details: 'Direct WireGuard P2P connection to Windows GPU SPECTER2 embedding server.',
    isInterMachine: true,
    lineStyle: 'dashed',
    sourceAttachment: 'right',
    destAttachment: 'left',
  },
];
