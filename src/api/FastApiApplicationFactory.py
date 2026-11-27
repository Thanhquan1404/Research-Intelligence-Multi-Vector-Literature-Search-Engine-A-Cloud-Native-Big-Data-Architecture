"""FastAPI application factory: initializes middleware, routing, and lifecycle hooks."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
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
from src.api.controller.v1.storage.StorageGrowthHistoryEndpoint import (
    router as storage_growth_router,
)
# [ARCHIVED: Apache Airflow Deactivated — Replaced by Standalone Managed Ingestion Worker]
# from src.api.controller.v1.airflow.AirflowSystemStatusEndpoint import (
#     router as airflow_status_router,
# )
# from src.api.controller.v1.airflow.AirflowOverviewEndpoint import (
#     router as airflow_overview_router,
# )
# from src.api.controller.v1.airflow.AirflowDagRunsEndpoint import (
#     router as airflow_runs_router,
# )
# from src.api.controller.v1.airflow.AirflowTriggerDagEndpoint import (
#     router as airflow_trigger_router,
# )
# from src.api.controller.v1.airflow.AirflowExecutionSettingsEndpoint import (
#     router as airflow_settings_router,
# )
from src.api.controller.v1.worker.WorkerStatusEndpoint import (
    router as worker_status_router,
)
from src.api.controller.v1.worker.WorkerOverviewEndpoint import (
    router as worker_overview_router,
)
from src.api.controller.v1.worker.WorkerRunsEndpoint import (
    router as worker_runs_router,
)
from src.api.controller.v1.worker.WorkerSettingsEndpoint import (
    router as worker_settings_router,
)
from src.api.controller.v1.worker.WorkerControlEndpoint import (
    router as worker_control_router,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)


@asynccontextmanager
async def _app_lifespan(app: FastAPI):
    """FastAPI application lifespan: initializes periodic CSV storage sampler worker."""
    from src.domain.services.storage_growth_temporal_sampler_service import (
        StorageGrowthTemporalSamplerService,
    )
    from src.infrastructure.repositories.csv_storage_growth_history_repository import (
        CsvStorageGrowthHistoryRepository,
    )
    from src.infrastructure.adapters.minio_s3_storage_telemetry_adapter import (
        MinioS3StorageTelemetryAdapter,
    )
    from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (
        PostgresqlStorageTelemetryAdapter,
    )

    sampler = StorageGrowthTemporalSamplerService(
        repository=CsvStorageGrowthHistoryRepository(),
        minio_port=MinioS3StorageTelemetryAdapter(),
        postgres_port=PostgresqlStorageTelemetryAdapter(),
    )
    # Ensure initial baseline row exists in CSV on boot
    sampler.ensure_baseline_sample_recorded()

    stop_event = asyncio.Event()
    bg_task = asyncio.create_task(
        sampler.run_periodic_sampling_loop(interval_seconds=900.0, stop_event=stop_event)
    )

    yield

    # Clean shutdown of background sampling loop
    stop_event.set()
    bg_task.cancel()
    try:
        await bg_task
    except asyncio.CancelledError:
        pass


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
        lifespan=_app_lifespan,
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
    app.include_router(storage_growth_router, prefix="/api/v1")
    # [ARCHIVED: Apache Airflow Routers Unmounted — Replaced by /api/v1/worker/*]
    # app.include_router(airflow_status_router, prefix="/api/v1")
    # app.include_router(airflow_overview_router, prefix="/api/v1")
    # app.include_router(airflow_runs_router, prefix="/api/v1")
    # app.include_router(airflow_trigger_router, prefix="/api/v1")
    # app.include_router(airflow_settings_router, prefix="/api/v1")
    app.include_router(worker_status_router, prefix="/api/v1")
    app.include_router(worker_overview_router, prefix="/api/v1")
    app.include_router(worker_runs_router, prefix="/api/v1")
    app.include_router(worker_settings_router, prefix="/api/v1")
    app.include_router(worker_control_router, prefix="/api/v1")

    @app.api_route("/health", methods=["GET", "HEAD"], tags=["Observability"], operation_id="system_health_check")
    def health_check() -> dict[str, str]:
        """Health check endpoint for container probes and uptime monitors."""
        return {"status": "HEALTHY", "service": "arxiv-multi-vector-search-api"}

    return app
