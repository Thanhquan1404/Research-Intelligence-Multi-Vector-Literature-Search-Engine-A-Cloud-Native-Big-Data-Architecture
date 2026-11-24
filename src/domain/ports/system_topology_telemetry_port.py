"""Domain port interface for querying system topology connections and inspection telemetry."""

from __future__ import annotations

from typing import Any, Protocol


class SystemTopologyTelemetryPort(Protocol):
    """Protocol for probing and querying live system topology connections and link diagnostics."""

    def get_topology_connections_overview(self) -> dict[str, Any]:
        """Collect dynamic status, latency, and heartbeat timestamps for all system connections.

        Returns:
            Dictionary containing 'summary' and 'connections' lists conforming to Section 1 schema.
        """
        ...

    def get_connection_inspector_detail(self, connection_id: str) -> dict[str, Any] | None:
        """Collect deep diagnostic metrics (jitter, packet loss, socket status, error details) for a connection.

        Args:
            connection_id: Identifier of the connection link (e.g., 'conn-1', 'conn-7').

        Returns:
            Dictionary containing detailed link diagnostics or None if connection is unknown.
        """
        ...
