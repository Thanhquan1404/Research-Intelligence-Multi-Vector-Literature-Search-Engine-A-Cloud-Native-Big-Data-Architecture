"""FastAPI endpoint adapter for multi-vector search: routes HTTP requests to application handler."""

from __future__ import annotations

from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, status

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.DTO.search.MultiVectorSearchResponseDTO import (
    MultiVectorSearchResponseDTO,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)

_search_handler_provider: Callable[[], MultiVectorSearchHandler] | None = None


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
    response_model=MultiVectorSearchResponseDTO,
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
) -> MultiVectorSearchResponseDTO:
    """Thin HTTP endpoint adapter delegating execution to MultiVectorSearchHandler."""
    try:
        return handler.handle(request)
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
