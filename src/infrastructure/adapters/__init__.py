"""Concrete external adapters for HTTP APIs, PDF extraction, events, and rendering."""

from __future__ import annotations

from src.infrastructure.adapters.arxiv_atom_api_http_client import ArxivApiClient
from src.infrastructure.adapters.arxiv_pdf_binary_downloader import ArxivPdfFetcher
from src.infrastructure.adapters.daily_rotating_jsonl_event_emitter import (
    JsonlEventEmitter,
)
from src.infrastructure.adapters.pypdf_arxiv_document_extractor import PypdfExtractor
from src.infrastructure.adapters.rich_terminal_telemetry_dashboard import (
    RichTerminalDashboard,
)

__all__ = [
    "ArxivApiClient",
    "ArxivPdfFetcher",
    "JsonlEventEmitter",
    "PypdfExtractor",
    "RichTerminalDashboard",
]
