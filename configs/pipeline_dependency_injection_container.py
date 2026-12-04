"""Composition root / Dependency Injection container assembling pipeline and dashboard use cases."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from configs.arxiv_pipeline_orchestration_config import (
    ArxivPipelineOrchestrationConfig,
)
from configs.filesystem_storage_path_config import StoragePathConfig
from configs.ingestion_worker_orchestration_config import (
    IngestionWorkerOrchestrationConfig,
)
from configs.kafka_streaming_orchestration_config import (
    KafkaStreamingOrchestrationConfig,
)
from configs.kaggle_csv_ingestion_config import KaggleCsvIngestionConfig
from configs.minio_storage_service_config import MinioStorageServiceConfig
from configs.multi_vector_search_config import MultiVectorSearchConfig
from configs.pgvector_storage_config import PgvectorStorageConfig
from configs.pyspark_lake_processing_config import PySparkLakeProcessingConfig
from configs.rich_terminal_dashboard_config import RichTerminalDashboardConfig
from configs.semantic_chunking_orchestration_config import (
    SemanticChunkingOrchestrationConfig,
)
from configs.specter_model_orchestration_config import (
    SpecterModelOrchestrationConfig,
)
from configs.vectorization_orchestration_config import (
    VectorizationOrchestrationConfig,
)
from src.application.stations.arxiv_api_connectivity_health_station import (
    ArxivApiConnectivityHealthStation,
)
from src.application.stations.arxiv_paper_ingestion_station import (
    ArxivPaperIngestionStation,
)
from src.application.stations.arxiv_paper_structuring_station import (
    ArxivPaperStructuringStation,
)
from src.application.stations.arxiv_paper_vectorization_station import (
    ArxivPaperVectorizationStation,
)
from src.application.stations.arxiv_quality_audit_station import (
    ArxivQualityAuditStation,
)
from src.application.use_cases.run_arxiv_100k_scale_use_case import (
    RunArxiv100kScaleUseCase,
)
from src.application.use_cases.run_arxiv_pipeline_use_case import (
    RunArxivPipelineUseCase,
)
from src.application.use_cases.run_kaggle_csv_ingestion_use_case import (
    RunKaggleCsvIngestionUseCase,
)
from src.infrastructure.adapters.chunked_kaggle_csv_paper_reader_adapter import (
    ChunkedKaggleCsvPaperReaderAdapter,
)
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)
from src.application.use_cases.run_litsearch_benchmark_use_case import (
    RunLitSearchBenchmarkUseCase,
)
from src.application.use_cases.run_managed_ingestion_worker_use_case import (
    RunManagedIngestionWorkerUseCase,
)
from src.application.use_cases.run_rich_terminal_dashboard_use_case import (
    RunRichTerminalDashboardUseCase,
)
from src.application.use_cases.vectorize_arxiv_parquet_use_case import (
    VectorizeArxivParquetUseCase,
)
from src.application.Features.search.MultiVectorSearchHandler import (
    MultiVectorSearchHandler,
)
from src.application.Features.search.MultiVectorSearchValidator import (
    MultiVectorSearchValidator,
)
from src.domain.ports.cross_encoder_reranker_port import (
    CrossEncoderRerankerPort,
)
from src.domain.ports.dead_letter_queue_port import (
    DeadLetterQueuePort,
    NullDeadLetterQueue,
)
from src.domain.ports.hierarchical_paper_parquet_serializer_port import (
    HierarchicalPaperParquetSerializerPort,
)
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.paper_lake_reader_port import (
    PaperLakeReaderPort,
)
from src.domain.ports.paper_vector_repository_port import (
    PaperVectorRepositoryPort,
)
from src.domain.ports.parquet_data_lake_storage_port import (
    NullParquetDataLakeStorage,
    ParquetDataLakeStoragePort,
)
from src.domain.ports.pipeline_telemetry_event_emitter_port import (
    EventEmitterPort,
    NullEventEmitter,
)
from src.domain.ports.rejected_paper_registry_port import (
    RejectedPaperRegistryPort,
)
from src.domain.ports.specter_model_embedding_port import (
    SpecterModelEmbeddingPort,
)
from src.domain.ports.streaming_event_producer_port import (
    NullStreamingEventProducer,
    StreamingEventProducerPort,
)
from src.domain.ports.transient_blob_storage_port import (
    NullTransientBlobStorage,
    TransientBlobStoragePort,
)
from src.domain.services.imrad_section_role_classifier import SectionRoleMapper
from src.domain.services.paper_embedding_aggregator import PaperEmbeddingAggregator
from src.domain.services.paper_nlp_text_preprocessor import PaperNlpTextPreprocessor
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
)
from src.domain.services.paper_representative_text_builder import (
    PaperRepresentativeTextBuilder,
)
from src.domain.services.search_candidate_quota_policy import (
    SearchCandidateQuotaPolicy,
)
from src.domain.services.weighted_reciprocal_rank_fusion_service import (
    WeightedReciprocalRankFusionService,
)
from src.domain.services.semantic_similarity_chunker import SemanticSimilarityChunker
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorMathematicalIntegrityGate,
)
from src.infrastructure.adapters.arxiv_atom_api_http_client import ArxivApiClient
from src.infrastructure.adapters.arxiv_pdf_binary_downloader import ArxivPdfFetcher
from src.infrastructure.adapters.daily_rotating_jsonl_event_emitter import (
    JsonlEventEmitter,
)
from src.infrastructure.adapters.filesystem_paper_lake_reader_adapter import (
    FilesystemPaperLakeReaderAdapter,
)
from src.infrastructure.adapters.huggingface_litsearch_loader_adapter import (
    HuggingFaceLitSearchLoaderAdapter,
)
from src.infrastructure.adapters.kafka_dead_letter_queue_adapter import (
    KafkaDeadLetterQueueAdapter,
)
from src.infrastructure.adapters.kafka_topic_event_producer import (
    KafkaTopicEventProducer,
)
from src.infrastructure.adapters.local_filesystem_multi_vector_retriever_adapter import (
    LocalFilesystemMultiVectorRetrieverAdapter,
)
from src.infrastructure.adapters.minio_s3_parquet_data_lake_adapter import (
    MinioS3ParquetDataLakeAdapter,
)
from src.infrastructure.adapters.minio_s3_storage_telemetry_adapter import (
    MinioS3StorageTelemetryAdapter,
)
from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (
    PostgresqlStorageTelemetryAdapter,
)
from src.infrastructure.adapters.ssh_vm_disk_capacity_probe_adapter import (
    SshVmDiskCapacityProbeAdapter,
)
from src.infrastructure.adapters.minio_s3_transient_blob_storage_adapter import (
    MinioS3TransientBlobStorageAdapter,
)
from src.infrastructure.adapters.pipeline_stage_readiness_prober_adapter import (
    PipelineStageReadinessProberAdapter,
)
from src.infrastructure.adapters.pyarrow_hierarchical_parquet_serializer import (
    PyArrowHierarchicalParquetSerializer,
)
from src.infrastructure.adapters.pypdf_arxiv_document_extractor import (
    PypdfExtractor,
)
from src.infrastructure.adapters.pyspark_minio_parquet_reader_adapter import (
    PySparkMinioParquetReaderAdapter,
)
from src.infrastructure.adapters.rich_terminal_telemetry_dashboard import (
    RichTerminalDashboard,
)
from src.infrastructure.adapters.mock_cross_encoder_reranker_adapter import (
    MockCrossEncoderRerankerAdapter,
)
from src.infrastructure.adapters.sentence_transformers_cross_encoder_adapter import (
    SentenceTransformersCrossEncoderAdapter,
)
from src.infrastructure.adapters.specter2_direct_transformer_adapter import (
    Specter2DirectTransformerAdapter,
)
from src.infrastructure.adapters.specter2_tcp_client_adapter import (
    Specter2TcpClientAdapter,
)
from src.infrastructure.adapters.specter2_udp_client_adapter import (
    Specter2UdpClientAdapter,
)
from src.infrastructure.repositories.console_print_paper_vector_repository import (
    ConsolePrintPaperVectorRepository,
)
from src.infrastructure.repositories.filesystem_arxiv_paper_repository import (
    FilesystemDocumentRepository,
)
from src.infrastructure.repositories.json_ingestion_worker_state_repository import (
    JsonIngestionWorkerStateRepository,
)
from src.infrastructure.repositories.json_rejected_paper_registry import (
    JsonRejectedPaperRegistry,
)
from src.infrastructure.repositories.postgresql_pgvector_paper_repository import (
    PostgresqlPgvectorPaperRepository,
)
from src.domain.entities.ingestion_worker_state import IngestionWorkerSettings
from src.shared.dot_env_file_loader import load_dot_env


class PipelineDependencyInjectionContainer:
    """Composition Root wiring configs and infrastructure adapters into application use cases."""

    def __init__(
        self,
        storage_config: StoragePathConfig | None = None,
        pipeline_config: ArxivPipelineOrchestrationConfig | None = None,
        dashboard_config: RichTerminalDashboardConfig | None = None,
        kafka_config: KafkaStreamingOrchestrationConfig | None = None,
        minio_config: MinioStorageServiceConfig | None = None,
        pgvector_config: PgvectorStorageConfig | None = None,
        specter_config: SpecterModelOrchestrationConfig | None = None,
        chunking_config: SemanticChunkingOrchestrationConfig | None = None,
        spark_config: PySparkLakeProcessingConfig | None = None,
        vectorization_config: VectorizationOrchestrationConfig | None = None,
        search_config: MultiVectorSearchConfig | None = None,
        worker_config: IngestionWorkerOrchestrationConfig | None = None,
    ) -> None:
        load_dot_env()
        self.storage_config = storage_config or StoragePathConfig()
        self.pipeline_config = pipeline_config or ArxivPipelineOrchestrationConfig()
        self.dashboard_config = dashboard_config or RichTerminalDashboardConfig()
        self.kafka_config = kafka_config or KafkaStreamingOrchestrationConfig.from_env()
        self.minio_config = minio_config or MinioStorageServiceConfig.from_env()
        self.pgvector_config = pgvector_config or PgvectorStorageConfig.from_env()
        self.specter_config = specter_config or SpecterModelOrchestrationConfig.from_env()
        self.chunking_config = chunking_config or SemanticChunkingOrchestrationConfig.from_env()
        self.spark_config = spark_config or PySparkLakeProcessingConfig.from_env()
        self.vectorization_config = vectorization_config or VectorizationOrchestrationConfig.from_env()
        self.search_config = search_config or MultiVectorSearchConfig.from_env()
        self.worker_config = worker_config or IngestionWorkerOrchestrationConfig.from_env()
        self.storage_config.ensure_dirs()

    def get_document_repository(self) -> FilesystemDocumentRepository:
        return FilesystemDocumentRepository(self.storage_config)

    def get_arxiv_api_client(self) -> ArxivApiClient:
        return ArxivApiClient(
            api_url=self.pipeline_config.arxiv_api_url,
            user_agent=self.pipeline_config.user_agent,
            timeout=self.pipeline_config.timeout,
            arxiv_sleep_seconds=self.pipeline_config.arxiv_sleep_seconds,
            metadata_batch_size=self.pipeline_config.metadata_batch_size,
            metadata_max_retries=self.pipeline_config.metadata_max_retries,
            metadata_backoff_base=self.pipeline_config.metadata_backoff_base,
            metadata_inter_batch_sleep=self.pipeline_config.metadata_inter_batch_sleep,
            pdf_url_template=self.pipeline_config.arxiv_pdf_template,
        )

    def get_pdf_downloader(self) -> ArxivPdfFetcher:
        return ArxivPdfFetcher(
            raw_dir=self.storage_config.raw_dir,
            user_agent=self.pipeline_config.user_agent,
            pdf_timeout=self.pipeline_config.pdf_timeout,
            arxiv_sleep_seconds=self.pipeline_config.arxiv_sleep_seconds,
            pdf_url_template=self.pipeline_config.arxiv_pdf_template,
        )

    def get_pdf_extractor(self) -> PypdfExtractor:
        return PypdfExtractor()

    def get_event_emitter(self, run_id: str = "") -> EventEmitterPort:
        if not self.pipeline_config.enable_telemetry_events:
            return NullEventEmitter()
        return JsonlEventEmitter(self.storage_config.events_dir, run_id=run_id)

    def get_streaming_producer(self) -> StreamingEventProducerPort:
        if not self.kafka_config.enabled:
            return NullStreamingEventProducer()
        return KafkaTopicEventProducer(
            bootstrap_servers=self.kafka_config.bootstrap_servers,
            client_id="arxiv-pipeline-producer",
            retries=self.kafka_config.max_retries,
        )

    def get_dead_letter_queue(self) -> DeadLetterQueuePort:
        if not self.kafka_config.enabled:
            return NullDeadLetterQueue()
        return KafkaDeadLetterQueueAdapter(
            producer=self.get_streaming_producer(),
            dlq_topic=self.kafka_config.dlq_topic,
        )

    def get_transient_blob_storage(self) -> TransientBlobStoragePort:
        if not self.minio_config.enabled:
            return NullTransientBlobStorage()
        return MinioS3TransientBlobStorageAdapter(
            endpoint_url=self.minio_config.endpoint_url,
            access_key=self.minio_config.access_key,
            secret_key=self.minio_config.secret_key,
            secure=self.minio_config.secure,
        )

    def get_parquet_data_lake(self) -> ParquetDataLakeStoragePort:
        if not self.minio_config.enabled:
            return NullParquetDataLakeStorage()
        return MinioS3ParquetDataLakeAdapter(
            endpoint_url=self.minio_config.endpoint_url,
            access_key=self.minio_config.access_key,
            secret_key=self.minio_config.secret_key,
            secure=self.minio_config.secure,
        )

    def get_parquet_serializer(self) -> HierarchicalPaperParquetSerializerPort:
        return PyArrowHierarchicalParquetSerializer()

    def build_health_station(self) -> ArxivApiConnectivityHealthStation:
        return ArxivApiConnectivityHealthStation(
            api=self.get_arxiv_api_client(),
            repo=self.get_document_repository(),
            save_report=True,
        )

    def get_rejected_paper_registry(self) -> RejectedPaperRegistryPort:
        return JsonRejectedPaperRegistry(
            Path(self.worker_config.state_dir) / "rejected_arxiv_ids.json"
        )

    def build_ingest_station(
        self,
        on_progress: Callable[[int, int, Any], None] | None = None,
    ) -> ArxivPaperIngestionStation:
        return ArxivPaperIngestionStation(
            api=self.get_arxiv_api_client(),
            downloader=self.get_pdf_downloader(),
            repo=self.get_document_repository(),
            categories=list(self.pipeline_config.categories),
            limit=self.pipeline_config.paper_limit,
            force_download=self.pipeline_config.force_download,
            on_progress=on_progress,
            producer=self.get_streaming_producer(),
            blob_storage=self.get_transient_blob_storage(),
            dlq=self.get_dead_letter_queue(),
            arvix_urls_topic=self.kafka_config.arvix_urls_topic,
            pdf_ready_topic=self.kafka_config.pdf_ready_topic,
            raw_staging_bucket=self.minio_config.raw_staging_bucket,
            max_raw_paper_size_bytes=self.pipeline_config.max_raw_paper_size_bytes,
            allow_overwrite_existing=self.pipeline_config.allow_overwrite_existing,
            parquet_lake=self.get_parquet_data_lake(),
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
            rejected_registry=self.get_rejected_paper_registry(),
            abstract_quality_gate=PaperTextQualityGateEvaluator(
                min_tokens=self.chunking_config.min_section_tokens,
                min_density=self.chunking_config.min_information_density,
            ),
            abstract_preprocessor=PaperNlpTextPreprocessor(),
        )

    def build_structuring_station(
        self,
        emitter: EventEmitterPort | None = None,
        on_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
    ) -> ArxivPaperStructuringStation:
        return ArxivPaperStructuringStation(
            repo=self.get_document_repository(),
            extractor=self.get_pdf_extractor(),
            api=self.get_arxiv_api_client(),
            emitter=emitter or self.get_event_emitter(),
            mapper=SectionRoleMapper(),
            min_total_chars=self.pipeline_config.min_total_chars,
            min_abstract_chars=self.pipeline_config.min_abstract_chars,
            max_unknown_sections=self.pipeline_config.max_unknown_sections,
            pdf_url_template=self.pipeline_config.arxiv_pdf_template,
            reprocess_only=self.pipeline_config.reprocess_only,
            on_progress=on_progress,
            producer=self.get_streaming_producer(),
            blob_storage=self.get_transient_blob_storage(),
            parquet_lake=self.get_parquet_data_lake(),
            parquet_serializer=self.get_parquet_serializer(),
            dlq=self.get_dead_letter_queue(),
            raw_staging_bucket=self.minio_config.raw_staging_bucket,
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
            json_extracted_topic=self.kafka_config.json_extracted_topic,
            allow_overwrite_existing=self.pipeline_config.allow_overwrite_existing,
            burn_raw_after_structuring=self.minio_config.burn_raw_after_structuring,
            rejected_registry=self.get_rejected_paper_registry(),
        )

    def build_audit_station(self) -> ArxivQualityAuditStation:
        return ArxivQualityAuditStation(
            repo=self.get_document_repository(),
            schema_prefix=self.pipeline_config.schema_prefix,
            target_error_rate_pct=self.pipeline_config.target_error_rate_pct,
            max_garbage_examples=self.pipeline_config.max_garbage_examples,
            include_stale=self.pipeline_config.include_stale_in_audit,
        )

    def build_pipeline_use_case(
        self,
        run_id: str = "",
        on_ingest_progress: Callable[[int, int, Any], None] | None = None,
        on_struct_progress: Callable[[int, int, dict[str, Any]], None] | None = None,
    ) -> RunArxivPipelineUseCase:
        emitter = self.get_event_emitter(run_id=run_id)
        return RunArxivPipelineUseCase(
            health_station=self.build_health_station(),
            ingest_station=self.build_ingest_station(on_progress=on_ingest_progress),
            structuring_station=self.build_structuring_station(
                emitter=emitter,
                on_progress=on_struct_progress,
            ),
            audit_station=self.build_audit_station(),
            skip_health_check=self.pipeline_config.skip_health_check,
            skip_ingest=self.pipeline_config.reprocess_only,
            run_audit=self.pipeline_config.run_audit,
        )

    def build_dashboard_use_case(self) -> RunRichTerminalDashboardUseCase:
        renderer = RichTerminalDashboard(
            events_dir=self.storage_config.events_dir,
            refresh_hz=self.dashboard_config.refresh_hz,
            from_start=self.dashboard_config.from_start,
        )
        return RunRichTerminalDashboardUseCase(renderer)

    def get_paper_lake_reader(self) -> PaperLakeReaderPort:
        """Return lake reader adapter: MinIO PySpark adapter if enabled; else local filesystem."""
        if self.minio_config.enabled and not self.vectorization_config.use_local_lake:
            return PySparkMinioParquetReaderAdapter(
                endpoint_url=self.minio_config.endpoint_url,
                access_key=self.minio_config.access_key,
                secret_key=self.minio_config.secret_key,
                lake_bucket=self.minio_config.parquet_lake_bucket,
                secure=self.minio_config.secure,
            )
        return FilesystemPaperLakeReaderAdapter(
            processing_dir=self.vectorization_config.local_processing_dir
        )

    def get_paper_vector_repository(self) -> PaperVectorRepositoryPort:
        """Return repository adapter: PostgreSQL pgvector if enabled; else console printer."""
        if (
            self.pgvector_config.enabled
            and self.vectorization_config.output_mode == "postgres"
        ):
            return PostgresqlPgvectorPaperRepository(
                host=self.pgvector_config.host,
                port=self.pgvector_config.port,
                dbname=self.pgvector_config.dbname,
                user=self.pgvector_config.user,
                password=self.pgvector_config.password,
                connect_timeout=self.pgvector_config.connect_timeout_seconds,
            )
        return ConsolePrintPaperVectorRepository(
            output_dir=self.storage_config.arxiv_process_dir
        )

    def get_specter_embedding_adapter(self) -> SpecterModelEmbeddingPort:
        """Return embedding adapter: TCP socket client, UDP client, or in-process transformer."""
        mode = self.specter_config.adapter_mode.lower()
        if mode in ("tcp_daemon", "daemon"):
            return Specter2TcpClientAdapter(
                host=self.specter_config.host,
                port=self.specter_config.port,
                api_key=self.specter_config.api_key,
                timeout=self.specter_config.timeout_seconds,
            )
        if mode == "udp_daemon":
            return Specter2UdpClientAdapter(
                host=self.specter_config.udp_host,
                port=self.specter_config.udp_port,
                timeout=self.specter_config.udp_timeout_seconds,
                buffer_size=self.specter_config.udp_buffer_size,
            )
        is_mock = mode == "mock"
        return Specter2DirectTransformerAdapter(
            model_name=self.specter_config.model_name,
            adapter_name=self.specter_config.adapter_name,
            device=self.specter_config.device,
            batch_size=self.specter_config.batch_size,
            force_synthetic_fallback=is_mock,
        )

    def build_vectorization_station(
        self,
        emitter: EventEmitterPort | None = None,
        on_progress: Callable[[int, int, str], None] | None = None,
        *,
        force_reembed: bool = False,
        limit: int | None = None,
    ) -> ArxivPaperVectorizationStation:
        """Build Station 5: ArxivPaperVectorizationStation."""
        preprocessor = PaperNlpTextPreprocessor()
        text_gate = PaperTextQualityGateEvaluator(
            min_tokens=self.chunking_config.min_section_tokens,
            min_density=self.chunking_config.min_information_density,
        )
        vector_gate = VectorMathematicalIntegrityGate(
            expected_dimension=self.specter_config.embedding_dimension
        )
        chunker = SemanticSimilarityChunker(
            strategy=self.chunking_config.strategy,
            percentile=self.chunking_config.percentile,
            fixed_threshold=self.chunking_config.fixed_threshold,
            min_tokens=self.chunking_config.min_tokens,
            max_tokens=self.chunking_config.max_tokens,
            window_size=self.chunking_config.window_size,
        )
        aggregator = PaperEmbeddingAggregator(
            alpha=self.chunking_config.fusion_alpha,
            integrity_gate=vector_gate,
        )

        return ArxivPaperVectorizationStation(
            lake_reader=self.get_paper_lake_reader(),
            embedding_model=self.get_specter_embedding_adapter(),
            vector_repo=self.get_paper_vector_repository(),
            preprocessor=preprocessor,
            chunker=chunker,
            aggregator=aggregator,
            text_gate=text_gate,
            vector_gate=vector_gate,
            emitter=emitter or self.get_event_emitter(),
            limit=self.vectorization_config.limit_papers if limit is None else limit,
            on_progress=on_progress,
            force_reembed=force_reembed,
            blob_storage=self.get_transient_blob_storage(),
            parquet_lake=self.get_parquet_data_lake(),
            rejected_registry=self.get_rejected_paper_registry(),
            raw_staging_bucket=self.minio_config.raw_staging_bucket,
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
        )

    def build_vectorization_use_case(
        self,
        emitter: EventEmitterPort | None = None,
        on_progress: Callable[[int, int, str], None] | None = None,
        *,
        force_reembed: bool = False,
    ) -> VectorizeArxivParquetUseCase:
        """Build VectorizeArxivParquetUseCase."""
        station = self.build_vectorization_station(
            emitter=emitter,
            on_progress=on_progress,
            force_reembed=force_reembed,
        )
        return VectorizeArxivParquetUseCase(vectorization_station=station)

    def get_cross_encoder_reranker(self) -> CrossEncoderRerankerPort:
        """Construct CrossEncoder adapter based on configuration."""
        mode = self.search_config.cross_encoder_adapter_mode
        if mode == "mock":
            return MockCrossEncoderRerankerAdapter()

        return SentenceTransformersCrossEncoderAdapter(
            model_name=self.search_config.cross_encoder_model_name,
            device=self.search_config.cross_encoder_device,
            batch_size=self.search_config.cross_encoder_batch_size,
            fallback_to_mock=self.search_config.cross_encoder_fallback_to_mock,
        )

    def get_multi_vector_retriever(
        self, force_local: bool = False
    ) -> MultiVectorPaperRetrieverPort:
        """Construct retriever adapter. Defaults to local lake if PostgreSQL disabled."""
        use_postgres = (
            not force_local
            and self.search_config.data_source != "local_filesystem"
            and self.pgvector_config.enabled
        )
        if use_postgres:
            return PostgresqlPgvectorPaperRepository(
                host=self.pgvector_config.host,
                port=self.pgvector_config.port,
                dbname=self.pgvector_config.dbname,
                user=self.pgvector_config.user,
                password=self.pgvector_config.password,
                connect_timeout=self.pgvector_config.connect_timeout_seconds,
            )

        return LocalFilesystemMultiVectorRetrieverAdapter(
            processing_dir=self.search_config.local_processing_dir
        )

    def build_multi_vector_search_handler(
        self, force_local: bool = False
    ) -> MultiVectorSearchHandler:
        """Assemble MultiVectorSearchHandler with all domain services and adapters."""
        rrf_service = WeightedReciprocalRankFusionService(
            weight_abstract=self.search_config.weight_abstract,
            weight_methods=self.search_config.weight_methods,
            k=self.search_config.rrf_k,
        )
        quota_policy = SearchCandidateQuotaPolicy(
            normal_dense=self.search_config.quota_dense_normal,
            normal_sparse=self.search_config.quota_sparse_normal,
            high_load_dense=self.search_config.quota_dense_high_load,
            high_load_sparse=self.search_config.quota_sparse_high_load,
            concurrency_threshold=self.search_config.concurrency_threshold_high_load,
            extreme_concurrency_threshold=self.search_config.extreme_concurrency_threshold,
        )
        text_builder = PaperRepresentativeTextBuilder()
        validator = MultiVectorSearchValidator()

        return MultiVectorSearchHandler(
            embedding_port=self.get_specter_embedding_adapter(),
            retriever_port=self.get_multi_vector_retriever(force_local=force_local),
            cross_encoder_port=self.get_cross_encoder_reranker(),
            rrf_service=rrf_service,
            quota_policy=quota_policy,
            text_builder=text_builder,
            validator=validator,
            min_similarity_score=self.search_config.min_similarity_score,
        )

    def get_worker_env_defaults(self) -> IngestionWorkerSettings:
        """Build initial IngestionWorkerSettings seeded from .env configuration."""
        return IngestionWorkerSettings(
            loop_interval_seconds=self.worker_config.loop_interval_seconds,
            paper_limit=self.worker_config.paper_limit,
            categories=list(self.worker_config.categories),
            force_download=self.worker_config.force_download,
            run_vectorization=self.worker_config.run_vectorization,
            config_source="env",
        )

    def get_worker_state_repository(self) -> JsonIngestionWorkerStateRepository:
        """Construct atomic JSON IPC state repository for the standalone worker."""
        return JsonIngestionWorkerStateRepository(
            state_dir=self.worker_config.state_dir,
            heartbeat_stale_threshold_seconds=self.worker_config.heartbeat_stale_threshold_seconds,
            max_history_entries=self.worker_config.max_history_entries,
        )

    def get_pipeline_stage_readiness_prober(self) -> PipelineStageReadinessProberAdapter:
        """Construct fail-closed 5-stage pipeline readiness prober aligned with .env."""
        return PipelineStageReadinessProberAdapter(
            arxiv_api_url=f"{self.pipeline_config.arxiv_api_url}?search_query=cat:cs.AI&max_results=1",
            kafka_enabled=self.kafka_config.enabled,
            kafka_bootstrap_servers=self.kafka_config.bootstrap_servers,
            minio_endpoint=self.minio_config.endpoint_url,
            pgvector_host=self.pgvector_config.host,
            pgvector_port=self.pgvector_config.port,
            specter_host=self.specter_config.host,
            specter_port=self.specter_config.port,
            timeout_seconds=self.worker_config.probe_timeout_seconds,
        )

    def build_pipeline_use_case_with_overrides(
        self,
        paper_limit: int,
        categories: list[str],
        force_download: bool,
        run_id: str = "",
    ) -> RunArxivPipelineUseCase:
        """Assemble Stations 1-4 pipeline use case with dynamic worker overrides."""
        emitter = self.get_event_emitter(run_id=run_id)
        ingest_station = ArxivPaperIngestionStation(
            api=self.get_arxiv_api_client(),
            downloader=self.get_pdf_downloader(),
            repo=self.get_document_repository(),
            categories=list(categories),
            limit=paper_limit,
            force_download=force_download,
            producer=self.get_streaming_producer(),
            blob_storage=self.get_transient_blob_storage(),
            dlq=self.get_dead_letter_queue(),
            arvix_urls_topic=self.kafka_config.arvix_urls_topic,
            pdf_ready_topic=self.kafka_config.pdf_ready_topic,
            raw_staging_bucket=self.minio_config.raw_staging_bucket,
            max_raw_paper_size_bytes=self.pipeline_config.max_raw_paper_size_bytes,
            allow_overwrite_existing=self.pipeline_config.allow_overwrite_existing,
            parquet_lake=self.get_parquet_data_lake(),
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
            rejected_registry=self.get_rejected_paper_registry(),
            abstract_quality_gate=PaperTextQualityGateEvaluator(
                min_tokens=self.chunking_config.min_section_tokens,
                min_density=self.chunking_config.min_information_density,
            ),
            abstract_preprocessor=PaperNlpTextPreprocessor(),
        )
        return RunArxivPipelineUseCase(
            health_station=self.build_health_station(),
            ingest_station=ingest_station,
            structuring_station=self.build_structuring_station(emitter=emitter),
            audit_station=self.build_audit_station(),
            skip_health_check=self.pipeline_config.skip_health_check,
            skip_ingest=self.pipeline_config.reprocess_only,
            run_audit=self.worker_config.run_audit,
        )

    def build_vectorization_use_case_with_limit(
        self, limit_papers: int
    ) -> VectorizeArxivParquetUseCase:
        """Assemble Station 5 vectorization use case with dynamic paper limit (<=0 = unlimited)."""
        from dataclasses import replace

        original_cfg = self.vectorization_config
        resolved_limit = None if limit_papers <= 0 else limit_papers
        try:
            self.vectorization_config = replace(original_cfg, limit_papers=resolved_limit)
            return self.build_vectorization_use_case()
        finally:
            self.vectorization_config = original_cfg

    def build_managed_ingestion_worker_use_case(self) -> RunManagedIngestionWorkerUseCase:
        """Assemble fail-closed RunManagedIngestionWorkerUseCase for scripts/run_worker.py."""
        return RunManagedIngestionWorkerUseCase(
            readiness_prober=self.get_pipeline_stage_readiness_prober(),
            state_repository=self.get_worker_state_repository(),
            pipeline_factory=self.build_pipeline_use_case_with_overrides,
            vectorization_factory=self.build_vectorization_use_case_with_limit,
        )

    def build_litsearch_benchmark_use_case(
        self,
        *,
        batch_size: int = 32,
        benchmark_dir: str = "benchmark/LitSearch",
    ) -> RunLitSearchBenchmarkUseCase:
        """Assemble Priority 1 princeton-nlp/LitSearch benchmark use case."""
        return RunLitSearchBenchmarkUseCase(
            dataset_port=HuggingFaceLitSearchLoaderAdapter(),
            embedding_port=self.get_specter_embedding_adapter(),
            vector_repo=self.get_paper_vector_repository(),
            parquet_lake=self.get_parquet_data_lake(),
            parquet_serializer=self.get_parquet_serializer(),
            search_handler=self.build_multi_vector_search_handler(),
            minio_telemetry=MinioS3StorageTelemetryAdapter() if self.minio_config.enabled else None,
            postgres_telemetry=PostgresqlStorageTelemetryAdapter() if self.pgvector_config.enabled else None,
            benchmark_dir=benchmark_dir,
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
            raw_pdf_bucket=self.minio_config.raw_staging_bucket,
            batch_size=batch_size,
        )

    def build_arxiv_100k_scale_use_case(
        self,
        *,
        batch_size: int = 32,
        arxiv_100k_dir: str = "benchmark/ArXiv100k",
        litsearch_dir: str = "benchmark/LitSearch",
    ) -> RunArxiv100kScaleUseCase:
        """Assemble Priority Plan 2 (10,000 -> 100,000 papers) scaling use case."""
        litsearch_uc = self.build_litsearch_benchmark_use_case(
            batch_size=batch_size,
            benchmark_dir=litsearch_dir,
        )
        return RunArxiv100kScaleUseCase(
            litsearch_use_case=litsearch_uc,
            arxiv_api=ArxivApiClient(
                api_url=self.pipeline_config.arxiv_api_url,
                user_agent=self.pipeline_config.user_agent,
                timeout=self.pipeline_config.timeout,
                arxiv_sleep_seconds=self.pipeline_config.arxiv_sleep_seconds,
                pdf_url_template=self.pipeline_config.arxiv_pdf_template,
            ),
            embedding_port=self.get_specter_embedding_adapter(),
            vector_repo=self.get_paper_vector_repository(),
            parquet_lake=self.get_parquet_data_lake(),
            parquet_serializer=self.get_parquet_serializer(),
            search_handler=self.build_multi_vector_search_handler(),
            readiness_prober=self.get_pipeline_stage_readiness_prober(),
            vm_disk_probe=SshVmDiskCapacityProbeAdapter(),
            minio_telemetry=MinioS3StorageTelemetryAdapter() if self.minio_config.enabled else None,
            postgres_telemetry=PostgresqlStorageTelemetryAdapter() if self.pgvector_config.enabled else None,
            parquet_lake_bucket=self.minio_config.parquet_lake_bucket,
            raw_pdf_bucket=self.minio_config.raw_staging_bucket,
            arxiv_100k_dir=arxiv_100k_dir,
            litsearch_dir=litsearch_dir,
            batch_size=batch_size,
        )

    def build_kaggle_csv_ingestion_use_case(self) -> RunKaggleCsvIngestionUseCase:
        """Assemble chunked 5-10 MB Kaggle CSV ingestion use case with Burn-Mode stations."""
        kaggle_cfg = KaggleCsvIngestionConfig.from_env()
        csv_stream = ChunkedKaggleCsvPaperReaderAdapter(
            csv_path=kaggle_cfg.csv_path,
            pdf_url_template=self.pipeline_config.arxiv_pdf_template,
        )
        return RunKaggleCsvIngestionUseCase(
            csv_stream=csv_stream,
            ingest_station=self.build_ingest_station(),
            structuring_station=self.build_structuring_station(),
            vectorization_station=self.build_vectorization_station(limit=0),
            doc_repo=self.get_document_repository(),
            vector_repo=self.get_paper_vector_repository(),
            rejected_registry=self.get_rejected_paper_registry(),
            abstract_quality_gate=PaperTextQualityGateEvaluator(min_tokens=50, min_density=0.80),
            checkpoint_path=kaggle_cfg.checkpoint_path,
        )
