"""FastAPI endpoint adapter for multi-vector search: routes HTTP requests to application handler."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import re
import uuid
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Response, status

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.DTO.search.MultiVectorSearchResponseDTO import (
    MultiVectorSearchResponseDTO,
)
from src.application.DTO.storage.CommonApiResponseEnvelope import ApiResponseEnvelope
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.domain.ports.transient_blob_storage_port import TransientBlobStoragePort
from src.shared.dot_env_file_loader import load_dot_env

_search_handler_provider: Callable[[], MultiVectorSearchHandler] | None = None
_raw_pdf_storage_provider: Callable[[], tuple[TransientBlobStoragePort, str]] | None = None
_VALID_ARXIV_ID_RE = re.compile(r"^[a-zA-Z0-9._-]+$")


def _default_raw_pdf_storage() -> tuple[TransientBlobStoragePort, str]:
    from src.infrastructure.adapters.minio_s3_transient_blob_storage_adapter import (
        MinioS3TransientBlobStorageAdapter,
    )

    load_dot_env()
    endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
    access_key = os.getenv("MINIO_USER") or os.getenv("MINIO_ROOT_USER") or "minioadmin"
    secret_key = os.getenv("MINIO_PASSWORD") or os.getenv("MINIO_ROOT_PASSWORD") or "minioadmin"
    secure = os.getenv("MINIO_SECURE", "false").lower() in ("true", "1", "yes")
    bucket = os.getenv("MINIO_RAW_BUCKET", "raw-arxiv-pdfs")
    return (
        MinioS3TransientBlobStorageAdapter(
            endpoint_url=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        ),
        bucket,
    )


def set_raw_pdf_storage_provider(
    provider: Callable[[], tuple[TransientBlobStoragePort, str]]
) -> None:
    """Register DI provider for raw PDF retrieval from MinIO."""
    global _raw_pdf_storage_provider
    _raw_pdf_storage_provider = provider


def get_raw_pdf_storage() -> tuple[TransientBlobStoragePort, str]:
    """Dependency provider resolving raw PDF storage adapter and bucket."""
    if _raw_pdf_storage_provider is not None:
        return _raw_pdf_storage_provider()
    return _default_raw_pdf_storage()


def set_search_handler_provider(
    provider: Callable[[], MultiVectorSearchHandler]
) -> None:
    """Register the dependency injection provider for MultiVectorSearchHandler."""
    global _search_handler_provider
    _search_handler_provider = provider


def get_search_handler() -> MultiVectorSearchHandler:
    """Dependency provider resolving MultiVectorSearchHandler."""
    if _search_handler_provider is None:
        raise RuntimeError(
            "MultiVectorSearchHandler provider has not been configured. "
            "Call set_search_handler_provider() at composition root initialization."
        )
    return _search_handler_provider()


router = APIRouter(prefix="/search", tags=["Multi-Vector Search"])


@router.post(
    "/multi-vector",
    response_model=ApiResponseEnvelope[MultiVectorSearchResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Execute multi-vector search with Weighted RRF and Cross-Encoder reranking",
    description=(
        "Retrieves research papers via dense abstract vector, dense method vector, and "
        "sparse BM25 full-text match. Fuses dense branches with Weighted Reciprocal Rank Fusion "
        "(0.4 abstract + 0.6 methods), enforces dynamic candidate quotas, and applies deep "
        "Cross-Encoder reranking (ms-marco-MiniLM-L6-v2) to return precise top-K results."
    ),
)
def search_multi_vector_endpoint(
    request: MultiVectorSearchRequestDTO,
    handler: MultiVectorSearchHandler = Depends(get_search_handler),
) -> ApiResponseEnvelope[MultiVectorSearchResponseDTO]:
    """Thin HTTP endpoint adapter delegating execution to MultiVectorSearchHandler."""
    try:
        data = handler.handle(request)
        return ApiResponseEnvelope[MultiVectorSearchResponseDTO](
            status_code=200,
            success=True,
            message=f"Multi-vector search returned {len(data.results)} ranked paper(s).",
            data=data,
            timestamp=datetime.now(timezone.utc).isoformat(),
            correlation_id=f"srch-{uuid.uuid4().hex[:8]}",
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(val_err),
        ) from val_err
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Multi-vector search execution failed: {exc}",
        ) from exc


@router.get(
    "/papers/{arxiv_id}/pdf",
    summary="Download raw paper PDF directly from MinIO S3 storage",
    response_class=Response,
)
def download_paper_pdf_from_minio_endpoint(
    arxiv_id: str,
    storage_ctx: tuple[TransientBlobStoragePort, str] = Depends(get_raw_pdf_storage),
) -> Response:
    """Serve stored raw PDF bytes directly from MinIO raw-arxiv-pdfs bucket."""
    if not _VALID_ARXIV_ID_RE.match(arxiv_id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid arXiv identifier format: '{arxiv_id}'.",
        )

    blob_storage, bucket = storage_ctx
    raw_key = f"raw/{arxiv_id}.pdf"
    if not blob_storage.blob_exists(bucket, raw_key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Raw PDF '{raw_key}' not found in MinIO bucket '{bucket}'. "
                "Ensure MINIO_BURN_RAW_AFTER_STRUCTURING=false if raw PDF retention is desired."
            ),
        )

    pdf_bytes = blob_storage.get_blob_bytes(bucket, raw_key)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{arxiv_id}.pdf"',
        },
    )
