"""FastAPI endpoint adapter for Memory-Mapped Vector & FTS Indexes telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.VectorIndexFootprintResponseDTO import (
    VectorIndexFootprintResponseDTO,
)
from src.application.Features.storage.VectorIndexFootprintHandler import (
    VectorIndexFootprintHandler,
)

def _create_default_handler() -> VectorIndexFootprintHandler:
    from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (
        PostgresqlStorageTelemetryAdapter,
    )

    return VectorIndexFootprintHandler(
        postgres_port=PostgresqlStorageTelemetryAdapter()
    )


_handler_provider: Callable[[], VectorIndexFootprintHandler] = _create_default_handler


def set_vector_index_handler_provider(
    provider: Callable[[], VectorIndexFootprintHandler]
) -> None:
    """Register the dependency injection provider for VectorIndexFootprintHandler."""
    global _handler_provider
    _handler_provider = provider


def get_vector_index_handler() -> VectorIndexFootprintHandler:
    """Dependency provider resolving VectorIndexFootprintHandler."""
    return _handler_provider()


router = APIRouter(prefix="/storage", tags=["Storage Telemetry"])


@router.get(
    "/vector-indexes",
    response_model=VectorIndexFootprintResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Memory-Mapped Vector & FTS Indexes metrics",
    description="Returns disk size, access method (HNSW_COSINE, GIN_FTS), and memory-mapped residency status for all indexes.",
)
def get_vector_indexes_endpoint(
    handler: VectorIndexFootprintHandler = Depends(get_vector_index_handler),
) -> VectorIndexFootprintResponseDTO:
    """Endpoint delegating execution to VectorIndexFootprintHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve vector index metrics: {exc}",
        ) from exc
