"""FastAPI application factory: initializes middleware, routing, and lifecycle hooks."""

from __future__ import annotations

from typing import Callable

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.controller.v1.search.MultiVectorSearchEndpoint import (
    router as search_router,
    set_search_handler_provider,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)


def create_fastapi_app(
    handler_provider: Callable[[], MultiVectorSearchHandler] | None = None,
) -> FastAPI:
    """Build and configure the production FastAPI ASGI application."""
    if handler_provider is not None:
        set_search_handler_provider(handler_provider)

    app = FastAPI(
        title="arXiv Research Intelligence & Multi-Vector Search API",
        version="1.0.0",
        description=(
            "Production scientific literature discovery engine leveraging SPECTER2 multi-vector "
            "embeddings, Weighted Reciprocal Rank Fusion (RRF), Dynamic Candidate Quotas, and "
            "Cross-Encoder deep reranking (ms-marco-MiniLM-L6-v2)."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount v1 routes
    app.include_router(search_router, prefix="/api/v1")

    @app.get("/health", tags=["Observability"])
    def health_check() -> dict[str, str]:
        """Health check endpoint for container probes and uptime monitors."""
        return {"status": "HEALTHY", "service": "arxiv-multi-vector-search-api"}

    return app
