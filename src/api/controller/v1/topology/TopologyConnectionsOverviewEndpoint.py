"""FastAPI endpoint adapter for System Topology Connections Overview telemetry (Section 1)."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.topology.TopologyConnectionsOverviewResponseDTO import (
    TopologyConnectionsOverviewResponseDTO,
)
from src.application.Features.topology.TopologyConnectionsOverviewHandler import (
    TopologyConnectionsOverviewHandler,
)


def _create_default_handler() -> TopologyConnectionsOverviewHandler:
    from src.infrastructure.adapters.system_topology_prober_adapter import (
        SystemTopologyProberAdapter,
    )

    return TopologyConnectionsOverviewHandler(telemetry_port=SystemTopologyProberAdapter())


_handler_provider: Callable[[], TopologyConnectionsOverviewHandler] = _create_default_handler


def set_topology_connections_handler_provider(
    provider: Callable[[], TopologyConnectionsOverviewHandler]
) -> None:
    """Register dependency injection provider for TopologyConnectionsOverviewHandler."""
    global _handler_provider
    _handler_provider = provider


def get_topology_connections_handler() -> TopologyConnectionsOverviewHandler:
    """Dependency provider resolving TopologyConnectionsOverviewHandler."""
    return _handler_provider()


router = APIRouter(prefix="/topology", tags=["System Topology Telemetry"])


@router.get(
    "/connections",
    response_model=TopologyConnectionsOverviewResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve system topology connections overview",
    description=(
        "Returns active dynamic status, latency, and heartbeat timestamps across all 7 monitored "
        "inter-service and inter-node connection links. Pure dynamic operational metrics (Rule 8)."
    ),
)
def get_topology_connections_endpoint(
    handler: TopologyConnectionsOverviewHandler = Depends(get_topology_connections_handler),
) -> TopologyConnectionsOverviewResponseDTO:
    """Endpoint delegating execution to TopologyConnectionsOverviewHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query system topology connections: {exc}",
        ) from exc
