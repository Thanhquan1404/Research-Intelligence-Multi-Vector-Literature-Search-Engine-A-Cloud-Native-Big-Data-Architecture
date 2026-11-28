"""Infrastructure adapter for interacting with Apache Airflow REST API via standard library."""

from __future__ import annotations

import base64
import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.entities.airflow_orchestration_entity import (
    AirflowDagRunDetail,
    AirflowExecutionSettings,
    AirflowSystemHealth,
    AirflowTaskInstanceDetail,
    AirflowTriggerResult,
)
from src.domain.ports.airflow_orchestration_port import AirflowOrchestrationPort

logger = logging.getLogger(__name__)


class AirflowRestApiClient(AirflowOrchestrationPort):
    """Clean HTTP client adapter targeting Apache Airflow REST API."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8088",
        username: str = "admin",
        password: str = "admin",
        timeout: float = 8.0,
        settings_file_path: Path | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._timeout = timeout
        if settings_file_path is None:
            self._settings_path = (
                Path(__file__).resolve().parent.parent.parent.parent
                / "data"
                / "airflow"
                / "execution_settings.json"
            )
        else:
            self._settings_path = settings_file_path

    @property
    def _auth_header(self) -> str:
        token = f"{self._username}:{self._password}".encode("utf-8")
        return f"Basic {base64.b64encode(token).decode('utf-8')}"

    def _http_get(self, endpoint: str) -> dict[str, Any]:
        """Perform authenticated HTTP GET request."""
        url = f"{self._base_url}{endpoint}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": self._auth_header,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = resp.read().decode("utf-8")
                return json.loads(data) if data else {}
        except Exception as e:
            logger.warning("Airflow HTTP GET failed for %s: %s", endpoint, e)
            raise ConnectionError(f"Airflow request to {endpoint} failed: {e}") from e

    def _http_post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform authenticated HTTP POST request."""
        url = f"{self._base_url}{endpoint}"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": self._auth_header,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = resp.read().decode("utf-8")
                return json.loads(data) if data else {}
        except Exception as e:
            logger.error("Airflow HTTP POST failed for %s: %s", endpoint, e)
            raise RuntimeError(f"Airflow POST to {endpoint} failed: {e}") from e

    def get_system_health(self) -> AirflowSystemHealth:
        """Query Airflow health endpoint."""
        try:
            # Note: /health on Airflow doesn't require auth, but can be checked directly
            url = f"{self._base_url}/health"
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))

            sched = raw.get("scheduler", {})
            meta = raw.get("metadatabase", {})
            sched_status = sched.get("status", "unknown")
            db_status = meta.get("status", "unknown")
            heartbeat = sched.get("latest_scheduler_heartbeat")

            is_healthy = sched_status == "healthy" and db_status == "healthy"
            return AirflowSystemHealth(
                scheduler_status=sched_status.capitalize() if sched_status else "Unknown",
                database_status=db_status.capitalize() if db_status else "Unknown",
                latest_scheduler_heartbeat=heartbeat,
                executor_type="LocalExecutor",
                executor_host="Node A (M3 Host)",
                is_healthy=is_healthy,
            )
        except Exception:
            return AirflowSystemHealth(
                scheduler_status="Offline",
                database_status="Offline",
                latest_scheduler_heartbeat=None,
                executor_type="LocalExecutor",
                executor_host="Node A (M3 Host)",
                is_healthy=False,
            )

    def list_dag_runs(
        self, dag_id: str = "arxiv_raw_ingestion_pipeline", limit: int = 15
    ) -> list[AirflowDagRunDetail]:
        """Fetch recent execution runs for a specified DAG."""
        try:
            endpoint = f"/api/v1/dags/{dag_id}/dagRuns?order_by=-execution_date&limit={limit}"
            raw = self._http_get(endpoint)
            runs = []
            for item in raw.get("dag_runs", []):
                run_id = item.get("dag_run_id", "")
                task_instances = self.get_task_instances(dag_id, run_id)

                # Compute duration
                start_dt = item.get("start_date")
                end_dt = item.get("end_date")
                duration_secs: float | None = None
                if start_dt and end_dt:
                    try:
                        s = datetime.fromisoformat(start_dt.replace("Z", "+00:00"))
                        e = datetime.fromisoformat(end_dt.replace("Z", "+00:00"))
                        duration_secs = (e - s).total_seconds()
                    except Exception:
                        pass

                runs.append(
                    AirflowDagRunDetail(
                        dag_run_id=run_id,
                        dag_id=item.get("dag_id", dag_id),
                        state=item.get("state", "unknown").capitalize(),
                        execution_date=item.get("execution_date", ""),
                        start_date=start_dt,
                        end_date=end_dt,
                        duration_seconds=duration_secs,
                        run_type=item.get("run_type", "unknown").capitalize(),
                        conf=item.get("conf") or {},
                        task_instances=task_instances,
                    )
                )
            return runs
        except Exception as e:
            logger.warning("Could not list DAG runs for %s: %s", dag_id, e)
            return []

    def get_task_instances(
        self, dag_id: str, dag_run_id: str
    ) -> list[AirflowTaskInstanceDetail]:
        """Fetch all station task instances for a specific DAG run."""
        try:
            endpoint = f"/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances"
            raw = self._http_get(endpoint)
            tasks = []
            for t in raw.get("task_instances", []):
                tasks.append(
                    AirflowTaskInstanceDetail(
                        task_id=t.get("task_id", ""),
                        state=t.get("state", "unknown").capitalize(),
                        duration_seconds=t.get("duration"),
                        start_date=t.get("start_date"),
                        end_date=t.get("end_date"),
                        operator=t.get("operator", "PipelineStationOperator"),
                        try_number=t.get("try_number", 1),
                    )
                )
            return tasks
        except Exception:
            return []

    def trigger_dag_run(
        self, dag_id: str, conf: dict[str, Any]
    ) -> AirflowTriggerResult:
        """Trigger an immediate DAG execution run with dynamic parameter payload."""
        endpoint = f"/api/v1/dags/{dag_id}/dagRuns"
        now_utc = datetime.now(timezone.utc).isoformat()
        payload = {
            "conf": conf,
        }
        res = self._http_post(endpoint, payload)
        return AirflowTriggerResult(
            dag_id=res.get("dag_id", dag_id),
            dag_run_id=res.get("dag_run_id", f"manual__{now_utc}"),
            state=res.get("state", "queued").capitalize(),
            execution_date=res.get("execution_date", now_utc),
            message=f"DAG {dag_id} triggered successfully on Node A Local Worker.",
        )

    def get_execution_settings(self) -> AirflowExecutionSettings:
        """Retrieve dynamic pipeline execution settings."""
        if self._settings_path.exists():
            try:
                data = json.loads(self._settings_path.read_text(encoding="utf-8"))
                return AirflowExecutionSettings(
                    schedule_interval=data.get("schedule_interval", "1h"),
                    batch_size=int(data.get("batch_size", 15)),
                    next_run_display=data.get("next_run_display", "Dynamic Schedule"),
                )
            except Exception:
                pass
        return AirflowExecutionSettings(
            schedule_interval="1h",
            batch_size=15,
            next_run_display="Hourly on the hour",
        )

    def update_execution_settings(
        self, settings: AirflowExecutionSettings
    ) -> AirflowExecutionSettings:
        """Persist updated pipeline execution settings."""
        self._settings_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schedule_interval": settings.schedule_interval,
            "batch_size": settings.batch_size,
            "next_run_display": settings.next_run_display,
        }
        self._settings_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return settings
