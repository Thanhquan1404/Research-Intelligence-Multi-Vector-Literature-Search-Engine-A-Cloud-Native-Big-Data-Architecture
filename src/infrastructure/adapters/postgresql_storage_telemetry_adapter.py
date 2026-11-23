"""Infrastructure adapter: queries live PostgreSQL relation footprints and vector indexes."""

from __future__ import annotations

import os
from typing import Any

from src.domain.ports.postgres_storage_telemetry_port import PostgresStorageTelemetryPort


class PostgresqlStorageTelemetryAdapter(PostgresStorageTelemetryPort):
    """Live PostgreSQL adapter querying relation and index footprint catalogs."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        dbname: str | None = None,
        user: str | None = None,
        password: str | None = None,
        timeout_seconds: float = 3.0,
    ) -> None:
        self._host = host or os.getenv("PGVECTOR_HOST", "100.124.35.38")
        self._port = port or int(os.getenv("PGVECTOR_PORT", "6432"))
        self._dbname = dbname or os.getenv("PGVECTOR_DB", "arxiv_vectors")
        self._user = user or os.getenv("PGVECTOR_USER", "ubuntu_cloudstorage")
        self._password = password or os.getenv("PGVECTOR_PASSWORD", "UbuntuCloudStorage12925!")
        self._timeout = timeout_seconds

    def _get_connection(self) -> Any:
        import psycopg2
        return psycopg2.connect(
            host=self._host,
            port=self._port,
            dbname=self._dbname,
            user=self._user,
            password=self._password,
            connect_timeout=int(self._timeout),
        )

    def get_table_footprints(self) -> list[dict[str, Any]]:
        """Fetch live row counts, data bytes, index bytes, and total footprint per table."""
        try:
            conn = self._get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT 
                    table_name,
                    pg_relation_size(quote_ident(table_name)) as data_bytes,
                    pg_indexes_size(quote_ident(table_name)) as index_bytes,
                    pg_total_relation_size(quote_ident(table_name)) as total_bytes
                FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """)
            rows = cur.fetchall()

            results: list[dict[str, Any]] = []
            for t_name, data_bytes, idx_bytes, total_bytes in rows:
                cur.execute(f"SELECT count(*) FROM {t_name};")
                count_res = cur.fetchone()
                r_count = count_res[0] if count_res else 0

                notes = (
                    "768-dim SPECTER2 Paper & Abstract Vectors"
                    if "embeddings" in t_name
                    else "Semantic sections (Methodology, Experiments)"
                    if "chunks" in t_name
                    else "Relational storage"
                )
                results.append({
                    "table_name": t_name,
                    "row_count": r_count,
                    "data_bytes": data_bytes,
                    "index_bytes": idx_bytes,
                    "total_bytes": total_bytes,
                    "notes": notes,
                })
            conn.close()
            return results
        except Exception:
            return []

    def get_vector_index_footprints(self) -> list[dict[str, Any]]:
        """Fetch index names, base tables, index types (HNSW/GIN), and disk size bytes."""
        try:
            conn = self._get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT 
                    i.indexname,
                    i.tablename,
                    am.amname as access_method,
                    pg_relation_size(quote_ident(i.indexname)) as size_bytes
                FROM pg_indexes i
                JOIN pg_class c ON c.relname = i.indexname
                JOIN pg_am am ON am.oid = c.relam
                WHERE i.schemaname = 'public'
                ORDER BY size_bytes DESC;
            """)
            rows = cur.fetchall()
            results: list[dict[str, Any]] = []
            for idx_name, tbl_name, am_name, size_bytes in rows:
                idx_type = (
                    "HNSW_COSINE"
                    if am_name == "hnsw"
                    else "GIN_FTS"
                    if am_name == "gin"
                    else "BTREE_PRIMARY"
                    if am_name == "btree"
                    else am_name.upper()
                )
                results.append({
                    "index_name": idx_name,
                    "table_name": tbl_name,
                    "index_type": idx_type,
                    "size_bytes": size_bytes,
                })
            conn.close()
            return results
        except Exception:
            return []

    def get_pgvector_domain_summary(self) -> dict[str, Any]:
        """Fetch aggregated metrics for embeddings rows, chunks rows, and index bytes."""
        try:
            conn = self._get_connection()
            cur = conn.cursor()

            # Embeddings
            cur.execute("""
                SELECT 
                    count(*),
                    pg_relation_size('arxiv_paper_embeddings')
                FROM arxiv_paper_embeddings;
            """)
            emb_row = cur.fetchone() or (0, 0)

            # Chunks
            cur.execute("""
                SELECT 
                    count(*),
                    pg_relation_size('arxiv_paper_chunks')
                FROM arxiv_paper_chunks;
            """)
            chk_row = cur.fetchone() or (0, 0)

            # Combined indexes and total
            cur.execute("""
                SELECT 
                    pg_indexes_size('arxiv_paper_embeddings') + pg_indexes_size('arxiv_paper_chunks'),
                    pg_total_relation_size('arxiv_paper_embeddings') + pg_total_relation_size('arxiv_paper_chunks');
            """)
            idx_row = cur.fetchone() or (0, 0)

            conn.close()
            return {
                "embeddings_rows": emb_row[0],
                "embeddings_bytes": emb_row[1],
                "chunks_rows": chk_row[0],
                "chunks_bytes": chk_row[1],
                "indexes_bytes": idx_row[0],
                "total_bytes": idx_row[1],
            }
        except Exception:
            return {
                "embeddings_rows": 0,
                "embeddings_bytes": 0,
                "chunks_rows": 0,
                "chunks_bytes": 0,
                "indexes_bytes": 0,
                "total_bytes": 0,
            }
