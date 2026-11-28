"""Standardized top-level response envelope for all API endpoints."""

from __future__ import annotations

from typing import Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponseEnvelope(BaseModel, Generic[T]):
    """Standardized top-level response envelope wrapping all API endpoint outputs."""

    status_code: int = Field(default=200, description="HTTP status code corresponding to outcome")
    success: bool = Field(default=True, description="Boolean flag indicating request success or business failure")
    message: str = Field(description="Human-readable informational or error summary message")
    data: T | None = Field(default=None, description="Typed hierarchical payload DTO")
    timestamp: str = Field(description="ISO-8601 UTC timestamp of response generation")
    correlation_id: str | None = Field(default=None, description="Distributed request tracing correlation ID")
