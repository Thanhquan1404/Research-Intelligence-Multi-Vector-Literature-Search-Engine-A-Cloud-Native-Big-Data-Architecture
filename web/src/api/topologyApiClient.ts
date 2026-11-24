/**
 * API client for interacting with System Topology connections and inspector endpoints.
 * Strictly adheres to Zero-Fallback Policy: on network or API failure, throws an actionable
 * exception rather than substituting synthetic fallback mock numbers.
 */

import {
  DynamicConnectionItem,
  TopologySummaryData,
  ConnectionInspectorDetailData,
} from '../types/topology.types';

export interface TopologyOverviewApiResponse {
  status_code: number;
  success: boolean;
  message: string;
  data: {
    summary: TopologySummaryData;
    connections: DynamicConnectionItem[];
  };
  timestamp: string;
  correlation_id?: string;
}

export interface ConnectionInspectorApiResponse {
  status_code: number;
  success: boolean;
  message: string;
  data: ConnectionInspectorDetailData;
  timestamp: string;
  correlation_id?: string;
}

export class TopologyApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = '') {
    this.baseUrl = baseUrl;
  }

  /**
   * Fetch Section 1: System Topology connections overview.
   */
  async getTopologyOverview(): Promise<{
    summary: TopologySummaryData;
    connections: DynamicConnectionItem[];
  }> {
    const url = `${this.baseUrl}/api/v1/topology/connections`;
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => '');
      throw new Error(
        `Failed to fetch system topology overview (HTTP ${response.status}): ${
          errorText || response.statusText
        }`
      );
    }

    const envelope: TopologyOverviewApiResponse = await response.json();
    if (!envelope.success || !envelope.data) {
      throw new Error(
        envelope.message || 'Server reported failure retrieving topology overview'
      );
    }

    return envelope.data;
  }

  /**
   * Fetch Section 2: Connection Inspector detail telemetry for a specific connection.
   */
  async getConnectionInspectorDetail(
    connectionId: string
  ): Promise<ConnectionInspectorDetailData> {
    const url = `${this.baseUrl}/api/v1/topology/connections/${encodeURIComponent(
      connectionId
    )}`;
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => '');
      throw new Error(
        `Failed to fetch connection inspector telemetry for '${connectionId}' (HTTP ${response.status}): ${
          errorText || response.statusText
        }`
      );
    }

    const envelope: ConnectionInspectorApiResponse = await response.json();
    if (!envelope.success || !envelope.data) {
      throw new Error(
        envelope.message || `Server reported failure retrieving diagnostics for '${connectionId}'`
      );
    }

    return envelope.data;
  }
}

export const topologyApiClient = new TopologyApiClient();
