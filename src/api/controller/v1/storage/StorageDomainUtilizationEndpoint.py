"""FastAPI endpoint adapter for Storage Domain Quota Utilization telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.StorageDomainUtilizationResponseDTO import (
    StorageDomainUtilizationResponseDTO,
)
from src.application.Features.storage.StorageDomainUtilizationHandler import (
    StorageDomainUtilizationHandler,
)

def _create_default_handler() -> StorageDomainUtilizationHandler:
    from src.infrastructure.adapters.minio_s3_storage_telemetry_adapter import (
        MinioS3StorageTelemetryAdapter,
    )
    from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (
        PostgresqlStorageTelemetryAdapter,
    )

    return StorageDomainUtilizationHandler(
        minio_port=MinioS3StorageTelemetryAdapter(),
        postgres_port=PostgresqlStorageTelemetryAdapter(),
    )


_handler_provider: Callable[[], StorageDomainUtilizationHandler] = _create_default_handler


def set_storage_domain_handler_provider(
    provider: Callable[[], StorageDomainUtilizationHandler]
) -> None:
    """Register the dependency injection provider for StorageDomainUtilizationHandler."""
    global _handler_provider
    _handler_provider = provider


def get_storage_domain_handler() -> StorageDomainUtilizationHandler:
    """Dependency provider resolving StorageDomainUtilizationHandler."""
    return _handler_provider()


router = APIRouter(prefix="/storage", tags=["Storage Telemetry"])


@router.get(
    "/domain-utilization",
    response_model=StorageDomainUtilizationResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Storage Domain Quota Utilization metrics",
    description=(
        "Returns dynamic disk consumption for Raw PDFs, Parquet Lake, pgvector database, and "
        "Ubuntu VM host disk headroom. Only Ubuntu VM host disk carries maximum capacity and percentage."
    ),
)
def get_storage_domain_utilization_endpoint(
    handler: StorageDomainUtilizationHandler = Depends(get_storage_domain_handler),
) -> StorageDomainUtilizationResponseDTO:
    """Endpoint delegating execution to StorageDomainUtilizationHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve storage domain utilization: {exc}",
        ) from exc
