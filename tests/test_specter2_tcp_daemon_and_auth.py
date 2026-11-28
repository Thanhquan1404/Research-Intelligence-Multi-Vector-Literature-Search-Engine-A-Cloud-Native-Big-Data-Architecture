"""Unit and integration tests for SPECTER2 TCP daemon and internal API key security."""

from __future__ import annotations

import socket
import time
import unittest

from src.infrastructure.adapters.specter2_direct_transformer_adapter import (
    Specter2DirectTransformerAdapter,
)
from src.infrastructure.adapters.specter2_tcp_client_adapter import (
    Specter2TcpClientAdapter,
)
from src.infrastructure.adapters.specter2_tcp_model_inference_daemon import (
    Specter2TcpModelInferenceDaemon,
)


def find_free_port() -> int:
    """Find an available TCP port for ephemeral test execution."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestSpecter2TcpDaemonAndAuth(unittest.TestCase):
    """Test TCP streaming communication, internal API key security, and error handling."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.port = find_free_port()
        cls.api_key = "test-secret-internal-key-999"
        cls.daemon = Specter2TcpModelInferenceDaemon(
            host="127.0.0.1",
            port=cls.port,
            api_key=cls.api_key,
            force_synthetic=True,  # Test without downloading real HuggingFace weights
        )
        cls.daemon.start(blocking=False)
        time.sleep(0.1)  # Brief warm-up for socket acceptance

    @classmethod
    def tearDownClass(cls) -> None:
        cls.daemon.stop()

    def test_successful_authenticated_inference(self) -> None:
        client = Specter2TcpClientAdapter(
            host="127.0.0.1",
            port=self.port,
            api_key=self.api_key,
            timeout=5.0,
        )
        texts = ["Attention is all you need", "Deep residual learning for image recognition"]
        vectors = client.embed_texts(texts)

        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 768)
        self.assertEqual(len(vectors[1]), 768)
        self.assertEqual(client.get_embedding_dimension(), 768)

    def test_unauthorized_call_rejected_with_permission_error(self) -> None:
        client = Specter2TcpClientAdapter(
            host="127.0.0.1",
            port=self.port,
            api_key="wrong-invalid-key",
            timeout=5.0,
        )
        with self.assertRaises(PermissionError) as ctx:
            client.embed_texts(["Unauthorized probe text"])

        self.assertIn("rejected authentication", str(ctx.exception))

    def test_missing_api_key_rejected(self) -> None:
        client = Specter2TcpClientAdapter(
            host="127.0.0.1",
            port=self.port,
            api_key="",  # Blank key when daemon requires one
            timeout=5.0,
        )
        with self.assertRaises(PermissionError):
            client.embed_texts(["Another unauthorized probe"])

    def test_empty_texts_returns_immediately(self) -> None:
        client = Specter2TcpClientAdapter(
            host="127.0.0.1",
            port=self.port,
            api_key=self.api_key,
        )
        self.assertEqual(client.embed_texts([]), [])

    def test_connection_failure_to_dead_port_raises_connection_error(self) -> None:
        dead_port = find_free_port()
        client = Specter2TcpClientAdapter(
            host="127.0.0.1",
            port=dead_port,
            api_key=self.api_key,
            timeout=0.5,
            max_retries=0,
        )
        with self.assertRaises(ConnectionError):
            client.embed_texts(["Probe to dead port"])

    def test_direct_adapter_fails_loudly_when_model_unloaded_and_synthetic_disabled(self) -> None:
        adapter = Specter2DirectTransformerAdapter(
            model_name="nonexistent/specter2-missing-model",
            force_synthetic_fallback=False,
        )
        with self.assertRaises(RuntimeError) as ctx:
            adapter.embed_texts(["Should fail loudly instead of returning synthetic sine waves"])
        self.assertIn("Failed to load SPECTER2 model", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
