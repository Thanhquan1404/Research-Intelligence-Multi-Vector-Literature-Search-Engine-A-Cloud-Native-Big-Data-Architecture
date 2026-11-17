"""Unit tests for PgBouncer and Gateway configuration resolution."""

import os
import unittest
from unittest.mock import patch

from configs.pgvector_storage_config import PgvectorStorageConfig


class TestPgbouncerAndGatewayConfigs(unittest.TestCase):
    def test_default_config_points_to_postgres_directly(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = PgvectorStorageConfig.from_env()
            self.assertFalse(cfg.use_pgbouncer)
            self.assertEqual(cfg.host, "localhost")
            self.assertEqual(cfg.port, 5432)
            self.assertEqual(cfg.pool_size, 6)

    def test_pgbouncer_enabled_routes_host_port_and_pool_size(self):
        env = {
            "PGBOUNCER_ENABLED": "true",
            "PGBOUNCER_HOST": "custom-pgbouncer-host",
            "PGBOUNCER_PORT": "6432",
            "PGBOUNCER_DEFAULT_POOL_SIZE": "15",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = PgvectorStorageConfig.from_env()
            self.assertTrue(cfg.use_pgbouncer)
            self.assertEqual(cfg.host, "custom-pgbouncer-host")
            self.assertEqual(cfg.port, 6432)
            self.assertEqual(cfg.pool_size, 15)

    def test_pgbouncer_explicit_port_override(self):
        env = {
            "PGBOUNCER_ENABLED": "true",
            "PGVECTOR_PORT": "6433",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = PgvectorStorageConfig.from_env()
            self.assertTrue(cfg.use_pgbouncer)
            self.assertEqual(cfg.port, 6433)


if __name__ == "__main__":
    unittest.main()
