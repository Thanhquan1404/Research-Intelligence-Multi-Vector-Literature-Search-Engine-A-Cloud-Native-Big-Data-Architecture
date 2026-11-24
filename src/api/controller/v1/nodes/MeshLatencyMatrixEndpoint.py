"""FastAPI endpoint adapter for Tailscale WireGuard Mesh Latency Matrix telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.nodes.MeshLatencyMatrixResponseDTO import (
    MeshLatencyMatrixResponseDTO,
)
from src.application.Features.nodes.MeshLatencyMatrixHandler import (
    MeshLatencyMatrixHandler,
)


def _create_default_handler() -> MeshLatencyMatrixHandler:
    from src.infrastructure.adapters.tailscale_network_node_prober_adapter import (
        TailscaleNetworkNodeProberAdapter,
    )

    return MeshLatencyMatrixHandler(prober_port=TailscaleNetworkNodeProberAdapter())


_handler_provider: Callable[[], MeshLatencyMatrixHandler] = _create_default_handler


def set_mesh_matrix_handler_provider(
    provider: Callable[[], MeshLatencyMatrixHandler]
) -> None:
    """Register dependency injection provider for MeshLatencyMatrixHandler."""
    global _handler_provider
    _handler_provider = provider


def get_mesh_matrix_handler() -> MeshLatencyMatrixHandler:
    """Dependency provider resolving MeshLatencyMatrixHandler."""
    return _handler_provider()


router = APIRouter(prefix="/nodes", tags=["Node Health Telemetry"])


@router.get(
    "/mesh-matrix",
    response_model=MeshLatencyMatrixResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Tailscale WireGuard Mesh Latency Matrix",
    description=(
        "Returns active roundtrip ping and packet loss across Tailscale mesh links. "
        "Explicitly marks empirically measured vs remote peer links."
    ),
)
def get_mesh_latency_matrix_endpoint(
    handler: MeshLatencyMatrixHandler = Depends(get_mesh_matrix_handler),
) -> MeshLatencyMatrixResponseDTO:
    """Endpoint delegating execution to MeshLatencyMatrixHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to measure mesh latency matrix: {exc}",
        ) from exc
