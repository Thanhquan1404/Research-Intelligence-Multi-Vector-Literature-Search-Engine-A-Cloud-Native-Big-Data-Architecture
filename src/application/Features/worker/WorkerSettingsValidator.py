"""Validator for runtime ingestion worker settings updates."""

from __future__ import annotations

import re

from src.application.DTO.worker.WorkerSettingsRequestDTO import (
    WorkerSettingsRequestDTO,
)

_ARXIV_CATEGORY_PATTERN = re.compile(r"^[a-zA-Z\-]+(\.[a-zA-Z\-]+)?$")


class WorkerSettingsValidator:
    """Validates loop interval, paper fetch limits, and arXiv category codes."""

    MIN_INTERVAL_SECONDS = 60
    MAX_INTERVAL_SECONDS = 86400
    MIN_PAPER_LIMIT = 1
    MAX_PAPER_LIMIT = 200

    def validate(self, request: WorkerSettingsRequestDTO) -> list[str]:
        """Return list of validation errors; empty list means valid."""
        errors: list[str] = []

        if not (self.MIN_INTERVAL_SECONDS <= request.loop_interval_seconds <= self.MAX_INTERVAL_SECONDS):
            errors.append(
                f"loop_interval_seconds must be between {self.MIN_INTERVAL_SECONDS} and {self.MAX_INTERVAL_SECONDS}."
            )

        if not (self.MIN_PAPER_LIMIT <= request.paper_limit <= self.MAX_PAPER_LIMIT):
            errors.append(
                f"paper_limit must be between {self.MIN_PAPER_LIMIT} and {self.MAX_PAPER_LIMIT}."
            )

        if request.categories is not None:
            cleaned = [c.strip() for c in request.categories if c and c.strip()]
            if not cleaned:
                errors.append("categories must contain at least one valid arXiv category code.")
            else:
                for cat in cleaned:
                    if not _ARXIV_CATEGORY_PATTERN.match(cat):
                        errors.append(f"Invalid arXiv category format: '{cat}'.")

        return errors
