"""FastAPI endpoint adapter for Connection Inspector Deep Diagnostics telemetry (Section 2)."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, Path, status

from src.application.DTO.topology.ConnectionInspectorDetailResponseDTO import (
    ConnectionInspectorDetailResponseDTO,
)
from src.application.Features.topology.ConnectionInspectorDetailHandler import (
    ConnectionInspectorDetailHandler,
)


def _create_default_handler() -> ConnectionInspectorDetailHandler:
    from src.infrastructure.adapters.system_topology_prober_adapter import (
        SystemTopologyProberAdapter,
    )

    return ConnectionInspectorDetailHandler(telemetry_port=SystemTopologyProberAdapter())


_handler_provider: Callable[[], ConnectionInspectorDetailHandler] = _create_default_handler


def set_connection_inspector_handler_provider(
    provider: Callable[[], ConnectionInspectorDetailHandler]
) -> None:
    """Register dependency injection provider for ConnectionInspectorDetailHandler."""
    global _handler_provider
    _handler_provider = provider


def get_connection_inspector_handler() -> ConnectionInspectorDetailHandler:
    """Dependency provider resolving ConnectionInspectorDetailHandler."""
    return _handler_provider()


router = APIRouter(prefix="/topology", tags=["System Topology Telemetry"])


@router.get(
    "/connections/{connection_id}",
    response_model=ConnectionInspectorDetailResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve detailed connection inspector diagnostics",
    description=(
        "Returns granular operational diagnostics for a specific connection link: RTT latency, "
        "jitter, packet loss %, last handshake, consecutive failure counts, and socket diagnostics."
    ),
)
def get_connection_inspector_endpoint(
    connection_id: str = Path(..., description="Unique connection ID (e.g., conn-1, conn-7)"),
    handler: ConnectionInspectorDetailHandler = Depends(get_connection_inspector_handler),
) -> ConnectionInspectorDetailResponseDTO:
    """Endpoint delegating execution to ConnectionInspectorDetailHandler."""
    try:
        response = handler.handle(connection_id)
        if response.status_code == 404:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=response.message,
            )
        return response
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query connection inspector diagnostics for '{connection_id}': {exc}",
        ) from exc
