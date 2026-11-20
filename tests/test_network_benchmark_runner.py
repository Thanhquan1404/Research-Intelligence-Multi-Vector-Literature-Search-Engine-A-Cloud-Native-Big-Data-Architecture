"""Unit tests for network benchmark calculations and gateway configuration syntax."""

import unittest
from pathlib import Path

from scripts.run_network_benchmark import calculate_percentiles


class TestNetworkBenchmarkRunner(unittest.TestCase):
    def test_calculate_percentiles_empty(self):
        pcts = calculate_percentiles([])
        self.assertEqual(pcts["p50"], 0.0)
        self.assertEqual(pcts["max"], 0.0)

    def test_calculate_percentiles_spread(self):
        latencies = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
        pcts = calculate_percentiles(latencies)
        self.assertEqual(pcts["min"], 10.0)
        self.assertEqual(pcts["p50"], 60.0)
        self.assertEqual(pcts["max"], 100.0)

    def test_nginx_conf_directives(self):
        nginx_conf_path = Path("docker/nginx/nginx.conf")
        self.assertTrue(nginx_conf_path.exists())
        content = nginx_conf_path.read_text(encoding="utf-8")

        # Verify rate-limiting zone and rate
        self.assertIn("zone=search_limit:10m rate=5r/s", content)
        # Verify rejection status 503
        self.assertIn("limit_req_status 503", content)
        # Verify burst 10 nodelay
        self.assertIn("limit_req zone=search_limit burst=10 nodelay", content)
        # Verify upstream definition
        self.assertIn("upstream fastapi_backend", content)

    def test_pgbouncer_ini_directives(self):
        pgbouncer_ini_path = Path("docker/pgbouncer/pgbouncer.ini")
        self.assertTrue(pgbouncer_ini_path.exists())
        content = pgbouncer_ini_path.read_text(encoding="utf-8")

        # Verify transaction pool mode
        self.assertIn("pool_mode = transaction", content)
        # Verify max client conn
        self.assertIn("max_client_conn = 100", content)
        # Verify default pool size
        self.assertIn("default_pool_size = 15", content)
        # Verify reserve pool size
        self.assertIn("reserve_pool_size = 5", content)
        # Verify reset query
        self.assertIn("server_reset_query = DISCARD ALL", content)


if __name__ == "__main__":
    unittest.main()
