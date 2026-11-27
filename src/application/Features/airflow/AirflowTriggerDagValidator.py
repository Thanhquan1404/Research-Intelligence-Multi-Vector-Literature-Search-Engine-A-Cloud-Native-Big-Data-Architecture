"""Input validation for triggering Airflow DAG runs."""

from __future__ import annotations

from src.application.DTO.airflow.AirflowTriggerDagRequestDTO import (
    AirflowTriggerDagRequestDTO,
)


class AirflowTriggerDagValidator:
    """Validates parameters before triggering DAG execution."""

    @staticmethod
    def validate(request: AirflowTriggerDagRequestDTO) -> None:
        """Ensure batch_size and categories are valid."""
        if not request.dag_id or not request.dag_id.strip():
            raise ValueError("dag_id must not be empty.")

        if request.batch_size < 1 or request.batch_size > 100:
            raise ValueError("batch_size must be between 1 and 100.")

        if not request.categories:
            raise ValueError("At least one arXiv category filter must be provided.")

        for cat in request.categories:
            if not cat or not cat.strip():
                raise ValueError("Category name cannot be empty.")
