/**
 * API client for interacting with Node Health & Tailscale Mesh Matrix endpoints.
 * Strictly adheres to Zero-Fallback Policy: on error or failure, throws exception
 * without substituting synthetic mock values.
 */

import {
  NodeHealthApiResponseEnvelope,
  NodeHealthDetail,
  MeshLatencyMatrixData,
} from '../types/nodeHealth.types';

interface RawServiceHealth {
  name: string;
  port: number;
  protocol: string;
  status: string;
  latency_ms?: number | null;
  details?: string | null;
}

interface RawNodeHostMetrics {
  cpu_pct?: number | null;
  memory_mb?: number | null;
  connections_count?: number | null;
  vram_mb?: number | null;
}

interface RawNodeDetail {
  id: string;
  name: string;
  host: string;
  role: string;
  os?: string | null;
  hardware?: string | null;
  ping_ms?: number | null;
  status: string;
  services: RawServiceHealth[];
  metrics: RawNodeHostMetrics;
}

interface RawNodeHealthOverviewData {
  total_nodes: number;
  healthy_nodes: number;
  nodes: RawNodeDetail[];
}

interface RawMeshLinkItem {
  source_node: string;
  destination_target: string;
  transport_layer: string;
  ping_ms?: number | null;
  packet_loss_pct?: number | null;
  route_link: string;
  is_empirically_measured: boolean;
}

interface RawMeshLatencyMatrixData {
  mtu: number;
  links: RawMeshLinkItem[];
}

async function fetchFromApi<T>(endpoint: string): Promise<T> {
  const res = await fetch(endpoint, {
    headers: {
      Accept: 'application/json',
    },
  });

  if (!res.ok) {
    throw new Error(`HTTP Error ${res.status} on ${endpoint}: ${res.statusText}`);
  }

  const envelope: NodeHealthApiResponseEnvelope<T> = await res.json();
  if (!envelope.success) {
    throw new Error(envelope.message || `API error returned from ${endpoint}`);
  }

  return envelope.data;
}

export const nodeHealthApiClient = {
  /**
   * Endpoint: GET /api/v1/nodes/health
   * Retrieves active network telemetry for cluster nodes.
   * Throws error on network disconnect - ZERO fallback mock data.
   */
  async getNodeHealthOverview(): Promise<{
    totalNodes: number;
    healthyNodes: number;
    nodes: NodeHealthDetail[];
  }> {
    const rawData = await fetchFromApi<RawNodeHealthOverviewData>('/api/v1/nodes/health');

    const mappedNodes: NodeHealthDetail[] = (rawData.nodes || []).map((node) => ({
      id: node.id,
      name: node.name,
      host: node.host,
      role: node.role,
      os: node.os,
      hardware: node.hardware,
      pingMs: node.ping_ms ?? null,
      status: node.status,
      services: (node.services || []).map((svc) => ({
        name: svc.name,
        port: svc.port,
        protocol: svc.protocol,
        status: svc.status,
        latencyMs: svc.latency_ms ?? null,
        details: svc.details ?? null,
      })),
      metrics: {
        cpuPct: node.metrics?.cpu_pct ?? null,
        memoryMb: node.metrics?.memory_mb ?? null,
        connectionsCount: node.metrics?.connections_count ?? null,
        vramMb: node.metrics?.vram_mb ?? null,
      },
    }));

    return {
      totalNodes: rawData.total_nodes,
      healthyNodes: rawData.healthy_nodes,
      nodes: mappedNodes,
    };
  },

  /**
   * Endpoint: GET /api/v1/nodes/mesh-matrix
   * Retrieves active Tailscale WireGuard mesh roundtrip latencies.
   * Throws error on network disconnect - ZERO fallback mock data.
   */
  async getMeshLatencyMatrix(): Promise<MeshLatencyMatrixData> {
    const rawData = await fetchFromApi<RawMeshLatencyMatrixData>('/api/v1/nodes/mesh-matrix');

    return {
      mtu: rawData.mtu,
      links: (rawData.links || []).map((link) => ({
        source_node: link.source_node,
        destination_target: link.destination_target,
        transport_layer: link.transport_layer,
        ping_ms: link.ping_ms ?? null,
        packet_loss_pct: link.packet_loss_pct ?? null,
        route_link: link.route_link,
        is_empirically_measured: link.is_empirically_measured,
      })),
    };
  },
};
