# Serendipy Backend

Local semantic search engine for documents - PDFs, Markdown, EPUB, and CSV files.

## Features

- **Semantic Search**: Uses multilingual E5 embeddings for German + English support
- **Hybrid Search**: Combines semantic search with BM25 keyword matching
- **Cross-Encoder Reranking**: Optional reranking for improved relevance
- **Multiple Formats**: PDF, Markdown, EPUB, CSV support
- **MPS Acceleration**: Optimized for Apple M1/M2 chips

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Run the server
uvicorn app.main:app --reload
```

## API Endpoints

- `POST /api/v1/search` - Semantic search
- `POST /api/v1/index` - Index documents
- `GET /api/v1/documents` - List indexed documents
- `GET /api/v1/health` - Health check

## Configuration

Set environment variables or create a `.env` file:

```
EMBEDDING_MODEL=intfloat/multilingual-e5-base
CHUNK_SIZE=512
CHUNK_OVERLAP=128
USE_HYBRID_SEARCH=true
USE_RERANKING=true
```
