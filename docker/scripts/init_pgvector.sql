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
    paper_vector VECTOR(768) NOT NULL,
    abstract_vector VECTOR(768) NOT NULL,
    method_vector VECTOR(768) NOT NULL,
    chunk_count INT NOT NULL DEFAULT 0,
    cluster_id INT NULL,
    centroid_distance FLOAT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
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
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- HNSW Indexes for Sub-Millisecond Cosine Similarity Search (<=>)
CREATE INDEX IF NOT EXISTS idx_arxiv_paper_vector_hnsw 
ON arxiv_paper_embeddings USING hnsw (paper_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_arxiv_method_vector_hnsw 
ON arxiv_paper_embeddings USING hnsw (method_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_arxiv_chunks_vector_hnsw 
ON arxiv_paper_chunks USING hnsw (chunk_vector vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Auxiliary Indexes for Fast JDBC Partitioning and Cluster Filtering
CREATE INDEX IF NOT EXISTS idx_arxiv_cluster_id ON arxiv_paper_embeddings(cluster_id);
CREATE INDEX IF NOT EXISTS idx_arxiv_category ON arxiv_paper_embeddings(primary_category);
