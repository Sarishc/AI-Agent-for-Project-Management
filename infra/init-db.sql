-- Initialize database with pgvector extension
-- This script runs automatically when the container starts for the first time

-- Create pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create a sample table to verify pgvector is working
CREATE TABLE IF NOT EXISTS embeddings_test (
    id SERIAL PRIMARY KEY,
    content TEXT,
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create an index for vector similarity search (optional, for future use)
-- CREATE INDEX ON embeddings_test USING ivfflat (embedding vector_cosine_ops);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO pmuser;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO pmuser;

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'Database initialized successfully with pgvector extension';
END $$;

