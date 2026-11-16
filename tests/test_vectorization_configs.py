"""Unit tests for vectorization configuration dataclasses."""

from __future__ import annotations

import unittest

from configs.pgvector_storage_config import PgvectorStorageConfig
from configs.pyspark_lake_processing_config import PySparkLakeProcessingConfig
from configs.semantic_chunking_orchestration_config import (
    SemanticChunkingOrchestrationConfig,
)
from configs.specter_model_orchestration_config import (
    SpecterModelOrchestrationConfig,
)
from configs.vectorization_orchestration_config import (
    VectorizationOrchestrationConfig,
)


class TestVectorizationConfigs(unittest.TestCase):
    def test_default_config_instantiations(self) -> None:
        pg_cfg = PgvectorStorageConfig()
        self.assertFalse(pg_cfg.enabled)
        self.assertEqual(pg_cfg.port, 5432)

        spark_cfg = PySparkLakeProcessingConfig()
        self.assertEqual(spark_cfg.master, "local[*]")
        self.assertEqual(spark_cfg.parallelism, 4)

        specter_cfg = SpecterModelOrchestrationConfig()
        self.assertEqual(specter_cfg.embedding_dimension, 768)

        chunk_cfg = SemanticChunkingOrchestrationConfig()
        self.assertEqual(chunk_cfg.strategy, "percentile")
        self.assertEqual(chunk_cfg.max_tokens, 512)

        vec_cfg = VectorizationOrchestrationConfig()
        self.assertTrue(vec_cfg.use_local_lake)
        self.assertEqual(vec_cfg.output_mode, "console")


if __name__ == "__main__":
    unittest.main()
