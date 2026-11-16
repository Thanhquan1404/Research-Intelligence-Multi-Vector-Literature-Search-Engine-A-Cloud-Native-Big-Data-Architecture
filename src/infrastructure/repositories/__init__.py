"""Infrastructure repository adapters."""

from __future__ import annotations

from src.infrastructure.repositories.filesystem_arxiv_paper_repository import (
    FilesystemDocumentRepository,
    StoragePathProvider,
)

__all__ = [
    "FilesystemDocumentRepository",
    "StoragePathProvider",
]
