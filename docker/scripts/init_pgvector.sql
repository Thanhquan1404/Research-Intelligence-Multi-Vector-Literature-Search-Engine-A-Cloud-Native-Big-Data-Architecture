-- ==============================================================================
-- Schema Initialization for PostgreSQL with pgvector extension
-- Supports arXiv Paper Multi-Vector Embeddings, Chunks, and PySpark ML Clustering
-- ==============================================================================

CREATE EXTENSION IF NOT EXISTS vector;

-- Holistic Paper Vector Representations
CREATE TABLE IF NOT EXISTS arxiv_paper_embeddings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    arxiv_id VARCHAR(64) UNIQUE NOT NULL,
    title TEXT NOT NULL,
    primary_category VARCHAR(64) NOT NULL,
    abstract_text TEXT NULL,
    paper_vector VECTOR(768) NOT NULL,
    abstract_vector VECTOR(768) NOT NULL,
    method_vector VECTOR(768) NULL,
    chunk_count INT NOT NULL DEFAULT 0,
    cluster_id INT NULL,
    centroid_distance FLOAT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Mathematical Integrity & Dimensionality Lock
    CONSTRAINT check_paper_vector_dims CHECK (vector_dims(paper_vector) = 768),
    CONSTRAINT check_paper_vector_norm CHECK (ABS(vector_norm(paper_vector) - 1.0) < 1e-4),
    CONSTRAINT check_abstract_vector_dims CHECK (vector_dims(abstract_vector) = 768),
    CONSTRAINT check_abstract_vector_norm CHECK (ABS(vector_norm(abstract_vector) - 1.0) < 1e-4),
    CONSTRAINT check_method_vector_valid CHECK (
        method_vector IS NULL 
        OR (vector_dims(method_vector) = 768 AND ABS(vector_norm(method_vector) - 1.0) < 1e-4)
    )
);

-- Granular Semantic Section Chunks
CREATE TABLE IF NOT EXISTS arxiv_paper_chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chunk_id VARCHAR(128) UNIQUE NOT NULL,
    arxiv_id VARCHAR(64) NOT NULL REFERENCES arxiv_paper_embeddings(arxiv_id) ON DELETE CASCADE,
    section_heading TEXT NOT NULL,
    imrad_role VARCHAR(32) NOT NULL,
    chunk_index INT NOT NULL,
    chunk_text TEXT NOT NULL,
    token_count INT NOT NULL,
    chunk_vector VECTOR(768) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Mathematical Integrity Constraints
    CONSTRAINT check_chunk_vector_dims CHECK (vector_dims(chunk_vector) = 768),
    CONSTRAINT check_chunk_vector_norm CHECK (ABS(vector_norm(chunk_vector) - 1.0) < 1e-4)
);

-- HNSW Indexes for Sub-Millisecond Cosine Similarity Search (<=>)
CREATE INDEX IF NOT EXISTS idx_arxiv_paper_vector_hnsw 
ON arxiv_paper_embeddings USING hnsw (paper_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_arxiv_abstract_vector_hnsw 
ON arxiv_paper_embeddings USING hnsw (abstract_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_arxiv_method_vector_hnsw 
ON arxiv_paper_embeddings USING hnsw (method_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_arxiv_chunks_vector_hnsw 
ON arxiv_paper_chunks USING hnsw (chunk_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Full-Text Search (GIN) Index for BM25 Sparse Search
CREATE INDEX IF NOT EXISTS idx_arxiv_paper_fts 
ON arxiv_paper_embeddings USING gin (to_tsvector('english', title || ' ' || COALESCE(abstract_text, '')));

-- Auxiliary Indexes for Fast JDBC Partitioning and Cluster Filtering
CREATE INDEX IF NOT EXISTS idx_arxiv_cluster_id ON arxiv_paper_embeddings(cluster_id);
CREATE INDEX IF NOT EXISTS idx_arxiv_category ON arxiv_paper_embeddings(primary_category);
