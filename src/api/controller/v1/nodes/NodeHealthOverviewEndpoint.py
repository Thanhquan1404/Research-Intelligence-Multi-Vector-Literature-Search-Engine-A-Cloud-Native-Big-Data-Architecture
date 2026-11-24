"""FastAPI endpoint adapter for Node Health Overview telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.nodes.NodeHealthOverviewResponseDTO import (
    NodeHealthOverviewResponseDTO,
)
from src.application.Features.nodes.NodeHealthOverviewHandler import (
    NodeHealthOverviewHandler,
)


def _create_default_handler() -> NodeHealthOverviewHandler:
    from src.infrastructure.adapters.tailscale_network_node_prober_adapter import (
        TailscaleNetworkNodeProberAdapter,
    )

    return NodeHealthOverviewHandler(prober_port=TailscaleNetworkNodeProberAdapter())


_handler_provider: Callable[[], NodeHealthOverviewHandler] = _create_default_handler


def set_node_health_handler_provider(
    provider: Callable[[], NodeHealthOverviewHandler]
) -> None:
    """Register dependency injection provider for NodeHealthOverviewHandler."""
    global _handler_provider
    _handler_provider = provider


def get_node_health_handler() -> NodeHealthOverviewHandler:
    """Dependency provider resolving NodeHealthOverviewHandler."""
    return _handler_provider()


router = APIRouter(prefix="/nodes", tags=["Node Health Telemetry"])


@router.get(
    "/health",
    response_model=NodeHealthOverviewResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve cluster Node Health overview",
    description=(
        "Returns active network probe results for Node A (Mac), Node B (Ubuntu VM), and "
        "Node C (Windows GPU). Enforces zero-fallback: unmeasured fields strictly return null."
    ),
)
def get_node_health_overview_endpoint(
    handler: NodeHealthOverviewHandler = Depends(get_node_health_handler),
) -> NodeHealthOverviewResponseDTO:
    """Endpoint delegating execution to NodeHealthOverviewHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to probe node health: {exc}",
        ) from exc
