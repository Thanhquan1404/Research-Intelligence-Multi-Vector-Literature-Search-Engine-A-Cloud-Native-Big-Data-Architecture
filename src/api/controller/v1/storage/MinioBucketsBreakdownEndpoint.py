"""FastAPI endpoint adapter for MinIO S3 Object Storage Buckets telemetry."""

from __future__ import annotations

from typing import Callable
from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.storage.MinioBucketsBreakdownResponseDTO import (
    MinioBucketsBreakdownResponseDTO,
)
from src.application.Features.storage.MinioBucketsBreakdownHandler import (
    MinioBucketsBreakdownHandler,
)

def _create_default_handler() -> MinioBucketsBreakdownHandler:
    from src.infrastructure.adapters.minio_s3_storage_telemetry_adapter import (
        MinioS3StorageTelemetryAdapter,
    )

    return MinioBucketsBreakdownHandler(minio_port=MinioS3StorageTelemetryAdapter())


_handler_provider: Callable[[], MinioBucketsBreakdownHandler] = _create_default_handler


def set_minio_buckets_handler_provider(
    provider: Callable[[], MinioBucketsBreakdownHandler]
) -> None:
    """Register the dependency injection provider for MinioBucketsBreakdownHandler."""
    global _handler_provider
    _handler_provider = provider


def get_minio_buckets_handler() -> MinioBucketsBreakdownHandler:
    """Dependency provider resolving MinioBucketsBreakdownHandler."""
    return _handler_provider()


router = APIRouter(prefix="/storage", tags=["Storage Telemetry"])


@router.get(
    "/minio-buckets",
    response_model=MinioBucketsBreakdownResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Retrieve MinIO S3 Object Storage Buckets metrics",
    description="Returns detailed object counts, total bytes, average file sizes, and formats for all monitored buckets.",
)
def get_minio_buckets_endpoint(
    handler: MinioBucketsBreakdownHandler = Depends(get_minio_buckets_handler),
) -> MinioBucketsBreakdownResponseDTO:
    """Endpoint delegating execution to MinioBucketsBreakdownHandler."""
    try:
        return handler.handle()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve MinIO bucket metrics: {exc}",
        ) from exc
