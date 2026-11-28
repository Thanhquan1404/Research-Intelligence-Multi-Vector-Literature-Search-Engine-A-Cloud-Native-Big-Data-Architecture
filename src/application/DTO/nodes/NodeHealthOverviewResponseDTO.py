"""DTO schemas for the Node Health Overview endpoint with zero-fallback nullability."""

from __future__ import annotations

from pydantic import BaseModel, Field
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope


class ServiceHealthDTO(BaseModel):
    """Telemetry record for an individual hosted network service."""

    name: str = Field(description="Service display name")
    port: int = Field(description="TCP or HTTP service port")
    protocol: str = Field(description="Transport protocol (HTTP, TCP, SQL, S3)")
    status: str = Field(description="Service availability status (UP or DOWN)")
    latency_ms: float | None = Field(default=None, description="Roundtrip probe latency in milliseconds (None if DOWN)")
    details: str | None = Field(default=None, description="Operational configuration details")


class NodeHostMetricsDTO(BaseModel):
    """Observable machine host metrics. Strictly None when unmeasurable over the network."""

    cpu_pct: float | None = Field(default=None, description="CPU utilization percentage (None on remote nodes without OS agents)")
    memory_mb: float | None = Field(default=None, description="Memory consumption in megabytes (None if unmeasured)")
    connections_count: int | None = Field(default=None, description="Active connection pool or socket count")
    vram_mb: float | None = Field(default=None, description="GPU VRAM allocation in megabytes (None if unmeasured)")


class NodeDetailDTO(BaseModel):
    """Comprehensive health status for a cluster compute node."""

    id: str = Field(description="Node unique identifier (node-a, node-b, node-c)")
    name: str = Field(description="Node display name")
    host: str = Field(description="IP address or hostname")
    role: str = Field(description="Domain functional role in the pipeline")
    os: str | None = Field(default=None, description="Operating system and architecture")
    hardware: str | None = Field(default=None, description="Hardware specifications summary")
    ping_ms: float | None = Field(default=None, description="Roundtrip network ping in ms (None if OFFLINE)")
    status: str = Field(description="Node operational status (HEALTHY, DEGRADED, OFFLINE)")
    services: list[ServiceHealthDTO] = Field(default_factory=list, description="List of hosted services")
    metrics: NodeHostMetricsDTO = Field(default_factory=NodeHostMetricsDTO, description="Host-level metrics")


class NodeHealthOverviewDataDTO(BaseModel):
    """Payload containing cluster node health overview."""

    total_nodes: int = Field(description="Total count of configured cluster nodes")
    healthy_nodes: int = Field(description="Count of currently healthy nodes")
    nodes: list[NodeDetailDTO] = Field(default_factory=list, description="List of node health records")


class NodeHealthOverviewResponseDTO(ApiResponseEnvelope[NodeHealthOverviewDataDTO]):
    """Standardized response envelope for GET /api/v1/nodes/health."""

    pass
