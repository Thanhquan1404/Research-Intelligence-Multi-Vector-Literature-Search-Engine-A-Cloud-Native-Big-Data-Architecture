"""Infrastructure repository adapter: persists paper vectors and chunks to PostgreSQL with pgvector."""

from __future__ import annotations

from typing import Any

from src.domain.entities.multi_vector_search_candidate import MultiVectorSearchCandidate
from src.domain.entities.paper_semantic_chunk import PaperSemanticChunk
from src.domain.entities.paper_vector_record import PaperVectorRecord
from src.domain.ports.multi_vector_paper_retriever_port import (
    MultiVectorPaperRetrieverPort,
)
from src.domain.ports.paper_vector_repository_port import PaperVectorRepositoryPort


class PostgresqlPgvectorPaperRepository(
    PaperVectorRepositoryPort, MultiVectorPaperRetrieverPort
):
    """PostgreSQL adapter using the pgvector extension for similarity storage and retrieval."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        dbname: str = "arxiv_vectors",
        user: str = "arxiv_admin",
        password: str = "arxiv_password",
        connect_timeout: float = 10.0,
    ) -> None:
        self._host = host
        self._port = port
        self._dbname = dbname
        self._user = user
        self._password = password
        self._connect_timeout = connect_timeout

    def _get_connection(self) -> Any:
        try:
            import psycopg2
            return psycopg2.connect(
                host=self._host,
                port=self._port,
                dbname=self._dbname,
                user=self._user,
                password=self._password,
                connect_timeout=int(self._connect_timeout),
            )
        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to PostgreSQL pgvector at {self._host}:{self._port}: {e}"
            ) from e

    def _format_vector(self, vec: list[float]) -> str:
        """Format Python float list into pgvector string '[v1, v2, ...]'."""
        return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"

    @staticmethod
    def _clean_pg_text(value: str | None) -> str | None:
        """Strip NUL (0x00) bytes forbidden in PostgreSQL UTF-8 TEXT columns."""
        return value.replace("\x00", "") if value is not None else None

    def save_paper_vector(self, record: PaperVectorRecord) -> None:
        """Persist or update paper vector record and all semantic chunks in PostgreSQL."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                # 1. Upsert into arxiv_paper_embeddings
                paper_vec_str = self._format_vector(record.paper_vector)
                abs_vec_str = self._format_vector(record.abstract_vector)
                method_vec_str = (
                    self._format_vector(record.method_vector)
                    if record.method_vector is not None
                    else None
                )

                cur.execute(
                    """
                    INSERT INTO arxiv_paper_embeddings (
                        arxiv_id, title, primary_category, abstract_text,
                        paper_vector, abstract_vector, method_vector, 
                        chunk_count, cluster_id, centroid_distance, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (arxiv_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        primary_category = EXCLUDED.primary_category,
                        abstract_text = EXCLUDED.abstract_text,
                        paper_vector = EXCLUDED.paper_vector,
                        abstract_vector = EXCLUDED.abstract_vector,
                        method_vector = EXCLUDED.method_vector,
                        chunk_count = EXCLUDED.chunk_count,
                        cluster_id = EXCLUDED.cluster_id,
                        centroid_distance = EXCLUDED.centroid_distance;
                    """,
                    (
                        self._clean_pg_text(record.arxiv_id),
                        self._clean_pg_text(record.title),
                        self._clean_pg_text(record.primary_category),
                        self._clean_pg_text(record.abstract_text),
                        paper_vec_str,
                        abs_vec_str,
                        method_vec_str,
                        record.chunk_count,
                        record.cluster_id,
                        record.centroid_distance,
                    ),
                )

                # 2. Upsert chunks
                for chunk in record.chunks:
                    chunk_vec_str = self._format_vector(chunk.vector)
                    cur.execute(
                        """
                        INSERT INTO arxiv_paper_chunks (
                            chunk_id, arxiv_id, section_heading, 
                            imrad_role, chunk_index, chunk_text, 
                            token_count, chunk_vector, created_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                        ON CONFLICT (chunk_id) DO UPDATE SET
                            section_heading = EXCLUDED.section_heading,
                            imrad_role = EXCLUDED.imrad_role,
                            chunk_text = EXCLUDED.chunk_text,
                            token_count = EXCLUDED.token_count,
                            chunk_vector = EXCLUDED.chunk_vector;
                        """,
                        (
                            self._clean_pg_text(chunk.chunk_id),
                            self._clean_pg_text(chunk.arxiv_id),
                            self._clean_pg_text(chunk.section_heading),
                            self._clean_pg_text(chunk.imrad_role),
                            chunk.chunk_index,
                            self._clean_pg_text(chunk.chunk_text),
                            chunk.token_count,
                            chunk_vec_str,
                        ),
                    )
            conn.commit()
        finally:
            conn.close()

    def save_paper_vectors_batch(self, records: list[PaperVectorRecord]) -> int:
        """Upsert multiple paper vector records and chunks over a single transaction."""
        if not records:
            return 0
        from psycopg2.extras import execute_values

        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                paper_rows_map = {
                    self._clean_pg_text(r.arxiv_id): (
                        self._clean_pg_text(r.arxiv_id),
                        self._clean_pg_text(r.title),
                        self._clean_pg_text(r.primary_category),
                        self._clean_pg_text(r.abstract_text),
                        self._format_vector(r.paper_vector),
                        self._format_vector(r.abstract_vector),
                        self._format_vector(r.method_vector) if r.method_vector is not None else None,
                        r.chunk_count,
                        r.cluster_id,
                        r.centroid_distance,
                    )
                    for r in records
                }
                paper_rows = list(paper_rows_map.values())
                execute_values(
                    cur,
                    """
                    INSERT INTO arxiv_paper_embeddings (
                        arxiv_id, title, primary_category, abstract_text,
                        paper_vector, abstract_vector, method_vector,
                        chunk_count, cluster_id, centroid_distance, created_at
                    ) VALUES %s
                    ON CONFLICT (arxiv_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        primary_category = EXCLUDED.primary_category,
                        abstract_text = EXCLUDED.abstract_text,
                        paper_vector = EXCLUDED.paper_vector,
                        abstract_vector = EXCLUDED.abstract_vector,
                        method_vector = EXCLUDED.method_vector,
                        chunk_count = EXCLUDED.chunk_count,
                        cluster_id = EXCLUDED.cluster_id,
                        centroid_distance = EXCLUDED.centroid_distance;
                    """,
                    paper_rows,
                    template="(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())",
                    page_size=64,
                )

                chunk_rows_map = {
                    self._clean_pg_text(c.chunk_id): (
                        self._clean_pg_text(c.chunk_id),
                        self._clean_pg_text(c.arxiv_id),
                        self._clean_pg_text(c.section_heading),
                        self._clean_pg_text(c.imrad_role),
                        c.chunk_index,
                        self._clean_pg_text(c.chunk_text),
                        c.token_count,
                        self._format_vector(c.vector),
                    )
                    for r in records
                    for c in r.chunks
                }
                chunk_rows = list(chunk_rows_map.values())
                if chunk_rows:
                    execute_values(
                        cur,
                        """
                        INSERT INTO arxiv_paper_chunks (
                            chunk_id, arxiv_id, section_heading,
                            imrad_role, chunk_index, chunk_text,
                            token_count, chunk_vector, created_at
                        ) VALUES %s
                        ON CONFLICT (chunk_id) DO UPDATE SET
                            section_heading = EXCLUDED.section_heading,
                            imrad_role = EXCLUDED.imrad_role,
                            chunk_text = EXCLUDED.chunk_text,
                            token_count = EXCLUDED.token_count,
                            chunk_vector = EXCLUDED.chunk_vector;
                        """,
                        chunk_rows,
                        template="(%s, %s, %s, %s, %s, %s, %s, %s, NOW())",
                        page_size=128,
                    )
            conn.commit()
            return len(records)
        finally:
            conn.close()

    def list_existing_arxiv_ids(self) -> set[str]:
        """Return all arXiv IDs currently stored in arxiv_paper_embeddings."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT arxiv_id FROM arxiv_paper_embeddings;")
                return {str(row[0]) for row in cur.fetchall() if row and row[0]}
        finally:
            conn.close()

    def paper_vector_exists(self, arxiv_id: str) -> bool:
        """Check if an embedding record already exists for the given paper."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM arxiv_paper_embeddings WHERE arxiv_id = %s;",
                    (arxiv_id,),
                )
                return cur.fetchone() is not None
        finally:
            conn.close()

    def get_paper_vector(self, arxiv_id: str) -> PaperVectorRecord | None:
        """Retrieve persisted paper vector record by arXiv ID."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT arxiv_id, title, primary_category, 
                           paper_vector::text, abstract_vector::text, method_vector::text, 
                           chunk_count, cluster_id, centroid_distance, created_at::text
                    FROM arxiv_paper_embeddings WHERE arxiv_id = %s;
                    """,
                    (arxiv_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None

                # Fetch chunks
                cur.execute(
                    """
                    SELECT chunk_id, arxiv_id, section_heading, imrad_role,
                           chunk_index, chunk_text, token_count, chunk_vector::text
                    FROM arxiv_paper_chunks WHERE arxiv_id = %s ORDER BY chunk_index ASC;
                    """,
                    (arxiv_id,),
                )
                chunk_rows = cur.fetchall()

                def _parse_vec(s: str) -> list[float]:
                    return [float(x) for x in s.strip("[]").split(",") if x.strip()]

                chunks = [
                    PaperSemanticChunk(
                        chunk_id=c[0],
                        arxiv_id=c[1],
                        section_heading=c[2],
                        imrad_role=c[3],
                        chunk_index=c[4],
                        chunk_text=c[5],
                        token_count=c[6],
                        vector=_parse_vec(c[7]),
                    )
                    for c in chunk_rows
                ]

                method_raw = row[5]
                method_vec = _parse_vec(method_raw) if method_raw is not None else None

                return PaperVectorRecord(
                    arxiv_id=row[0],
                    title=row[1],
                    primary_category=row[2],
                    paper_vector=_parse_vec(row[3]),
                    abstract_vector=_parse_vec(row[4]),
                    method_vector=method_vec,
                    chunks=chunks,
                    cluster_id=row[7],
                    centroid_distance=row[8],
                    extracted_at=row[9],
                )
        finally:
            conn.close()

    def search_similar_papers(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search papers by cosine distance (<=>)."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                vec_str = self._format_vector(query_vector)
                cur.execute(
                    """
                    SELECT arxiv_id, title, primary_category, 
                           (paper_vector <=> %s) AS distance
                    FROM arxiv_paper_embeddings
                    ORDER BY paper_vector <=> %s
                    LIMIT %s;
                    """,
                    (vec_str, vec_str, limit),
                )
                rows = cur.fetchall()
                return [
                    {
                        "arxiv_id": r[0],
                        "title": r[1],
                        "primary_category": r[2],
                        "cosine_distance": float(r[3]),
                        "cosine_similarity": 1.0 - float(r[3]),
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def search_similar_chunks(
        self, query_vector: list[float], limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search granular chunks by cosine distance (<=>)."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                vec_str = self._format_vector(query_vector)
                cur.execute(
                    """
                    SELECT chunk_id, arxiv_id, section_heading, chunk_text, 
                           (chunk_vector <=> %s) AS distance
                    FROM arxiv_paper_chunks
                    ORDER BY chunk_vector <=> %s
                    LIMIT %s;
                    """,
                    (vec_str, vec_str, limit),
                )
                rows = cur.fetchall()
                return [
                    {
                        "chunk_id": r[0],
                        "arxiv_id": r[1],
                        "section_heading": r[2],
                        "chunk_text": r[3],
                        "cosine_distance": float(r[4]),
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def search_by_abstract_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers ranked by cosine distance (<=>) on abstract_vector."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                vec_str = self._format_vector(query_vector)
                cur.execute(
                    """
                    SELECT arxiv_id, title, primary_category, 
                           COALESCE(abstract_text, '') AS abstract_text,
                           (abstract_vector <=> %s) AS distance,
                           chunk_count,
                           created_at::text
                    FROM arxiv_paper_embeddings
                    ORDER BY abstract_vector <=> %s
                    LIMIT %s;
                    """,
                    (vec_str, vec_str, limit),
                )
                rows = cur.fetchall()
                return [
                    MultiVectorSearchCandidate(
                        arxiv_id=r[0],
                        title=r[1],
                        primary_category=r[2],
                        abstract_text=r[3],
                        dense_abstract_distance=float(r[4]),
                        chunk_count=int(r[5] or 0),
                        ingested_at_utc=r[6],
                    )
                    for r in rows
                ]
        finally:
            conn.close()

    def search_by_method_vector(
        self, query_vector: list[float], limit: int = 30
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers ranked by cosine distance (<=>) on method_vector."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                vec_str = self._format_vector(query_vector)
                cur.execute(
                    """
                    SELECT arxiv_id, title, primary_category, 
                           COALESCE(abstract_text, '') AS abstract_text,
                           (method_vector <=> %s) AS distance,
                           chunk_count,
                           created_at::text
                    FROM arxiv_paper_embeddings
                    WHERE method_vector IS NOT NULL
                      AND (method_vector <=> %s) < 1.0
                    ORDER BY method_vector <=> %s
                    LIMIT %s;
                    """,
                    (vec_str, vec_str, vec_str, limit),
                )
                rows = cur.fetchall()
                return [
                    MultiVectorSearchCandidate(
                        arxiv_id=r[0],
                        title=r[1],
                        primary_category=r[2],
                        abstract_text=r[3],
                        dense_method_distance=float(r[4]),
                        chunk_count=int(r[5] or 0),
                        ingested_at_utc=r[6],
                    )
                    for r in rows
                ]
        finally:
            conn.close()

    def search_by_text_bm25(
        self, query_text: str, limit: int = 10
    ) -> list[MultiVectorSearchCandidate]:
        """Search papers using PostgreSQL Full-Text Search ts_rank_cd."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT arxiv_id, title, primary_category, 
                           COALESCE(abstract_text, '') AS abstract_text,
                           ts_rank_cd(
                               to_tsvector('english', title || ' ' || COALESCE(abstract_text, '')), 
                               plainto_tsquery('english', %s)
                           ) AS rank_score,
                           chunk_count,
                           created_at::text
                    FROM arxiv_paper_embeddings
                    WHERE to_tsvector('english', title || ' ' || COALESCE(abstract_text, '')) @@ plainto_tsquery('english', %s)
                    ORDER BY rank_score DESC
                    LIMIT %s;
                    """,
                    (query_text, query_text, limit),
                )
                rows = cur.fetchall()
                return [
                    MultiVectorSearchCandidate(
                        arxiv_id=r[0],
                        title=r[1],
                        primary_category=r[2],
                        abstract_text=r[3],
                        sparse_score=float(r[4]),
                        chunk_count=int(r[5] or 0),
                        ingested_at_utc=r[6],
                    )
                    for r in rows
                ]
        finally:
            conn.close()
