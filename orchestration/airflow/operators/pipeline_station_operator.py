"""Clean Architecture Airflow Operator Adapter.

Wraps any domain PipelineStationProtocol station into a native Airflow BaseOperator.
Maintains strict layer separation: src/domain and src/application never import Airflow.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from airflow.exceptions import AirflowException
from airflow.models.baseoperator import BaseOperator
from airflow.utils.context import Context

from src.application.stations.pipeline_station_protocol import (
    PipelineStationProtocol,
    StationResult,
)

logger = logging.getLogger(__name__)


class PipelineStationOperator(BaseOperator):
    """Executes a Clean Architecture PipelineStationProtocol and records outcomes to XCom."""

    def __init__(
        self,
        station_factory: Callable[[Context], PipelineStationProtocol],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.station_factory = station_factory

    def execute(self, context: Context) -> dict[str, Any]:
        """Execute the station work, log telemetry, and push clean summary to XCom."""
        logger.info("Instantiating station for Airflow task '%s'...", self.task_id)
        station: PipelineStationProtocol = self.station_factory(context)

        logger.info("Executing station '%s' on Local Host worker...", station.station_name)
        result: StationResult = station.execute()

        if result.status == "FAIL":
            error_msg = f"Station '{result.station_name}' failed execution: {result.error}"
            logger.error(error_msg)
            raise AirflowException(error_msg)

        logger.info(
            "Station '%s' finished with status '%s'. Details: %s",
            result.station_name,
            result.status,
            result.details,
        )

        return {
            "station_name": result.station_name,
            "status": result.status,
            "details": result.details,
        }
