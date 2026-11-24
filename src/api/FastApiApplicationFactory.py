"""FastAPI application factory: initializes middleware, routing, and lifecycle hooks."""

from __future__ import annotations

from typing import Callable

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.controller.v1.search.MultiVectorSearchEndpoint import (
    router as search_router,
    set_search_handler_provider,
)
from src.api.controller.v1.storage.StorageDomainUtilizationEndpoint import (
    router as storage_domain_router,
)
from src.api.controller.v1.storage.MinioBucketsBreakdownEndpoint import (
    router as minio_buckets_router,
)
from src.api.controller.v1.storage.PostgresTableFootprintEndpoint import (
    router as postgres_tables_router,
)
from src.api.controller.v1.storage.VectorIndexFootprintEndpoint import (
    router as vector_indexes_router,
)
from src.api.controller.v1.nodes.NodeHealthOverviewEndpoint import (
    router as node_health_router,
)
from src.api.controller.v1.nodes.MeshLatencyMatrixEndpoint import (
    router as mesh_matrix_router,
)
from src.api.controller.v1.topology.TopologyConnectionsOverviewEndpoint import (
    router as topology_connections_router,
)
from src.api.controller.v1.topology.ConnectionInspectorDetailEndpoint import (
    router as connection_inspector_router,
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
    app.include_router(storage_domain_router, prefix="/api/v1")
    app.include_router(minio_buckets_router, prefix="/api/v1")
    app.include_router(postgres_tables_router, prefix="/api/v1")
    app.include_router(vector_indexes_router, prefix="/api/v1")
    app.include_router(node_health_router, prefix="/api/v1")
    app.include_router(mesh_matrix_router, prefix="/api/v1")
    app.include_router(topology_connections_router, prefix="/api/v1")
    app.include_router(connection_inspector_router, prefix="/api/v1")

    @app.api_route("/health", methods=["GET", "HEAD"], tags=["Observability"])
    def health_check() -> dict[str, str]:
        """Health check endpoint for container probes and uptime monitors."""
        return {"status": "HEALTHY", "service": "arxiv-multi-vector-search-api"}

    return app
