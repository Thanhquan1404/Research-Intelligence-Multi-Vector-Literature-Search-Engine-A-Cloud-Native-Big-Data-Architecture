"""FastAPI endpoint adapter for PostgreSQL 17 Table Disk Footprint telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.PostgresTableFootprintResponseDTO import (
    PostgresTableFootprintResponseDTO,
)
from src.application.Features.storage.PostgresTableFootprintHandler import (
    PostgresTableFootprintHandler,
)

def _create_default_handler() -> PostgresTableFootprintHandler:
    from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (
        PostgresqlStorageTelemetryAdapter,
    )

    return PostgresTableFootprintHandler(
        postgres_port=PostgresqlStorageTelemetryAdapter()
    )


_handler_provider: Callable[[], PostgresTableFootprintHandler] = _create_default_handler


def set_postgres_table_handler_provider(
    provider: Callable[[], PostgresTableFootprintHandler]
) -> None:
    """Register the dependency injection provider for PostgresTableFootprintHandler."""
    global _handler_provider
    _handler_provider = provider


def get_postgres_table_handler() -> PostgresTableFootprintHandler:
    """Dependency provider resolving PostgresTableFootprintHandler."""
    return _handler_provider()


router = APIRouter(prefix="/storage", tags=["Storage Telemetry"])


@router.get(
    "/postgres-tables",
    response_model=PostgresTableFootprintResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve PostgreSQL Table Disk Footprints",
    description="Returns live tuple row counts, relation data bytes, index bytes, and total disk footprint for vector tables.",
)
def get_postgres_tables_endpoint(
    handler: PostgresTableFootprintHandler = Depends(get_postgres_table_handler),
) -> PostgresTableFootprintResponseDTO:
    """Endpoint delegating execution to PostgresTableFootprintHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve PostgreSQL table footprints: {exc}",
        ) from exc
