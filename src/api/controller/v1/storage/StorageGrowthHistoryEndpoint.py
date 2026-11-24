"""FastAPI endpoint adapter for Cumulative Storage Growth History telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.application.DTO.storage.StorageGrowthHistoryResponseDTO import (
    StorageGrowthHistoryResponseDTO,
)
from src.application.Features.storage.StorageGrowthHistoryHandler import (
    StorageGrowthHistoryHandler,
)


def _create_default_handler() -> StorageGrowthHistoryHandler:
    from src.infrastructure.repositories.csv_storage_growth_history_repository import (
        CsvStorageGrowthHistoryRepository,
    )

    return StorageGrowthHistoryHandler(repository=CsvStorageGrowthHistoryRepository())


_handler_provider: Callable[[], StorageGrowthHistoryHandler] = _create_default_handler


def set_storage_growth_handler_provider(
    provider: Callable[[], StorageGrowthHistoryHandler]
) -> None:
    """Register dependency injection provider for StorageGrowthHistoryHandler."""
    global _handler_provider
    _handler_provider = provider


def get_storage_growth_handler() -> StorageGrowthHistoryHandler:
    """Dependency provider resolving StorageGrowthHistoryHandler."""
    return _handler_provider()


router = APIRouter(prefix="/storage", tags=["Storage Telemetry"])


@router.get(
    "/growth-history",
    response_model=StorageGrowthHistoryResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve cumulative lakehouse storage growth history",
    description=(
        "Returns temporal cumulative storage points filtered and downsampled by visualization unit: "
        "'6h' (past 6 hours), 'hours' (past 7 days), 'weeks' (past 3 months), 'months' (past 12 months), "
        "or 'years' (past 10 years). Bounded to ≤168 points to prevent UI overload."
    ),
)
def get_storage_growth_history_endpoint(
    unit: str = Query(
        "hours",
        description="Aggregation unit: '6h', 'hours' (7d), 'weeks' (3m), 'months' (12m), 'years' (10y)",
    ),
    handler: StorageGrowthHistoryHandler = Depends(get_storage_growth_handler),
) -> StorageGrowthHistoryResponseDTO:
    """Endpoint delegating execution to StorageGrowthHistoryHandler."""
    try:
        return handler.handle(unit=unit)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query storage growth history: {exc}",
        ) from exc
