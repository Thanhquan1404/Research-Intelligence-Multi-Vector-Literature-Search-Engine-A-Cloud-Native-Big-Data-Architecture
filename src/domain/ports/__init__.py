"""Domain port protocols for external system communication."""

from __future__ import annotations

from src.domain.ports.arxiv_atom_feed_api_port import ArxivApiPort
from src.domain.ports.arxiv_pdf_downloader_port import PdfDownloaderPort
from src.domain.ports.arxiv_pdf_extractor_port import PdfExtractorPort
from src.domain.ports.pipeline_telemetry_event_emitter_port import (
    EventEmitterPort,
    NullEventEmitter,
)

__all__ = [
    "ArxivApiPort",
    "EventEmitterPort",
    "NullEventEmitter",
    "PdfDownloaderPort",
    "PdfExtractorPort",
]
