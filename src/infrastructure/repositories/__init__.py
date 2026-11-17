"""Infrastructure repository adapters."""

from __future__ import annotations

from src.infrastructure.repositories.console_print_paper_vector_repository import (
    ConsolePrintPaperVectorRepository,
)
from src.infrastructure.repositories.filesystem_arxiv_paper_repository import (
    FilesystemDocumentRepository,
    StoragePathProvider,
)
from src.infrastructure.repositories.postgresql_pgvector_paper_repository import (
    PostgresqlPgvectorPaperRepository,
)

__all__ = [
    "ConsolePrintPaperVectorRepository",
    "FilesystemDocumentRepository",
    "PostgresqlPgvectorPaperRepository",
    "StoragePathProvider",
]
