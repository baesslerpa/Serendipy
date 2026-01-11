# Serendipy

A local semantic search system for your documents. Index PDFs, Markdown, EPUB, and CSV files, then discover connections between them using AI-powered semantic search.

## Features

- **Semantic Search** - Find documents by meaning, not just keywords
- **Hybrid Search** - Combines semantic embeddings with BM25 keyword matching
- **Multiple Formats** - Supports PDF, Markdown, EPUB, and CSV
- **Fully Offline** - Runs entirely on your machine, no cloud services
- **Apple Silicon Optimized** - Designed for MacBook M1/M2/M3
- **Document Discovery** - Find related documents and unexpected connections
- **Fast Indexing** - Incremental updates only re-index changed files

## Tech Stack

**Backend**
- Python 3.11+ with FastAPI
- Sentence Transformers for embeddings (German + English)
- ChromaDB vector database
- BM25 keyword indexing
- PyMuPDF & pdfplumber for PDF extraction

**Frontend**
- React 18 with TypeScript
- Vite build system
- TailwindCSS + Radix UI components
- React Query + Zustand

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- macOS (optimized for Apple Silicon)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Start the server
serendipy
# or: uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. View the docs at `http://localhost:8000/docs`.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The UI will be available at `http://localhost:5173`.

## Configuration

Create a `.env` file in the `backend` directory:

```env
# Path to your documents folder
DOCUMENTS_PATH=/path/to/your/documents

# Embedding model (default: multilingual)
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# Server settings
HOST=127.0.0.1
PORT=8000
DEBUG=true
```

## Usage

1. **Index your documents** - Point the system to your documents folder and run indexing
2. **Search** - Enter natural language queries to find relevant content
3. **Discover** - Explore related documents and find unexpected connections

## Project Structure

```
serendipy/
├── backend/
│   ├── app/
│   │   ├── api/          # REST API endpoints
│   │   ├── core/         # Chunking, embedding, vector store, BM25
│   │   ├── extractors/   # PDF, Markdown, EPUB, CSV extractors
│   │   ├── models/       # Pydantic data models
│   │   ├── services/     # Business logic
│   │   └── main.py       # FastAPI app
│   └── tests/
├── frontend/
│   └── src/
└── data/                 # ChromaDB and index storage
```

## Development

```bash
# Backend - run tests
cd backend
pytest

# Backend - lint & format
ruff check .
ruff format .

# Frontend - lint
cd frontend
npm run lint
```

## License

MIT
