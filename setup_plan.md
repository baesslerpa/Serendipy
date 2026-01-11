# Serendipy - Implementation Plan

## Übersicht

Lokales semantisches Suchsystem für PDFs und Plaintext-Dateien (Markdown, CSV, EPUB) auf MacBook M1/M2.

---

## Architektur-Entscheidungen

| Entscheidung | Empfehlung | Begründung |
|--------------|------------|------------|
| **Embedding-Modell** | `intfloat/multilingual-e5-base` | Beste Retrieval-Qualität, exzellenter DE/EN Support, 768 Dimensionen |
| **Chunk-Größe** | 512 Tokens, 128 Overlap (25%) | Optimal für E5, gute Kontexterhaltung |
| **Chunking-Methode** | Semantisch-rekursiv | Headers → Paragraphen → Sätze, nie mid-sentence |
| **Hybrid Search** | Ja, BM25 + Semantic mit RRF | Wichtig für Fachbegriffe ("BERT", "Transformer") |
| **Cross-Encoder Reranking** | Ja, `mmarco-mMiniLMv2-L12-H384-v1` | ~200ms extra, 10-20% bessere Relevanz |
| **Change Detection** | SHA-256 Hash + mtime-Optimierung | Zuverlässig, schnell für unveränderte Dateien |
| **Backend** | FastAPI + Uvicorn | Async, WebSocket-Support, automatische API-Docs |
| **Frontend** | React + Vite + ShadCN | Wie gewünscht |

---

## Projektstruktur

```
serendipy/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI Entry Point
│   │   ├── config.py               # Pydantic Settings
│   │   ├── api/
│   │   │   ├── router.py           # API Router
│   │   │   ├── search.py           # POST /search, /similar
│   │   │   ├── index.py            # POST /index, GET /status
│   │   │   ├── documents.py        # GET/DELETE /document
│   │   │   └── admin.py            # GET /stats, /health
│   │   ├── services/
│   │   │   ├── search_service.py   # Such-Orchestrierung
│   │   │   ├── index_service.py    # Indexierungs-Pipeline
│   │   │   └── watch_service.py    # File-Watching (watchdog)
│   │   ├── core/
│   │   │   ├── embedding.py        # E5-Modell + MPS
│   │   │   ├── vector_store.py     # ChromaDB Wrapper
│   │   │   ├── bm25_index.py       # BM25 mit rank_bm25
│   │   │   ├── reranker.py         # Cross-Encoder
│   │   │   └── chunker.py          # Semantisches Chunking
│   │   ├── extractors/
│   │   │   ├── base.py             # BaseExtractor ABC
│   │   │   ├── pdf_extractor.py    # PyMuPDF
│   │   │   ├── markdown_extractor.py
│   │   │   ├── epub_extractor.py   # ebooklib
│   │   │   └── csv_extractor.py    # pandas
│   │   ├── models/                 # Pydantic Models
│   │   └── db/                     # SQLite Metadata
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── search/             # SearchBar, Results, Filters
│   │   │   ├── documents/          # DocumentViewer, List
│   │   │   └── index/              # IndexProgress, FolderSelector
│   │   ├── pages/
│   │   ├── hooks/                  # useSearch, useWebSocket
│   │   └── lib/api.ts              # Axios Client
│   ├── package.json
│   └── vite.config.ts
├── data/                           # ChromaDB, BM25, SQLite
└── scripts/
    ├── setup.sh
    └── start.sh
```

---

## Implementierungsphasen

### Phase 1: Basis-Setup & Dokumenten-Extraktion
**Dateien:** `pyproject.toml`, `config.py`, `extractors/*.py`

1. Python-Projekt mit pyproject.toml aufsetzen
2. Konfiguration mit Pydantic Settings
3. PDF-Extraktor mit PyMuPDF implementieren
   - Text page-by-page extrahieren
   - Metadaten (Seitenzahl, Titel) erfassen
   - Fallback zu pdfplumber für komplexe PDFs
4. Markdown-Extraktor (direktes Einlesen + Header-Parsing)
5. EPUB-Extraktor mit ebooklib
6. CSV-Extraktor mit pandas

### Phase 2: Chunking & Embedding
**Dateien:** `chunker.py`, `embedding.py`, `vector_store.py`

1. Semantischer Chunker:
   ```python
   # Strategie:
   # 1. Split auf Headers (# ## ###)
   # 2. Split auf Paragraphen (\n\n)
   # 3. Split auf Sätze (NLTK punkt)
   # 4. Nie mid-sentence splitten
   # 5. Overlap: letzte 128 Tokens als Prefix
   ```
2. EmbeddingEngine mit E5-base:
   - MPS-Acceleration für M1/M2
   - `query:` und `passage:` Prefixes
   - Batch-Processing (32 Chunks)
3. ChromaDB-Setup mit persistenter Speicherung
4. Metadaten-Schema implementieren

### Phase 3: Such-Funktionalität
**Dateien:** `search_service.py`, `bm25_index.py`, `reranker.py`

1. Basis semantische Suche via ChromaDB
2. BM25-Index mit rank_bm25:
   ```python
   # Parallel Search + Reciprocal Rank Fusion
   # RRF_score = sum(1 / (60 + rank))
   ```
3. Hybrid Search kombinieren
4. Cross-Encoder Reranking (optional, konfigurierbar)
5. Kontext-Retrieval (umgebende Chunks laden)

### Phase 4: Backend-API
**Dateien:** `main.py`, `api/*.py`, `services/*.py`

1. FastAPI-App mit CORS für Frontend
2. Such-Endpoints:
   - `POST /api/v1/search` - Hauptsuche
   - `POST /api/v1/similar` - Ähnliche Dokumente
   - `GET /api/v1/document/{id}` - Dokument-Details
3. Index-Endpoints:
   - `POST /api/v1/index` - Indexierung starten
   - `GET /api/v1/index/status/{job_id}` - Progress
   - `DELETE /api/v1/document/{id}` - Entfernen
4. Admin-Endpoints: `/stats`, `/health`, `/config`
5. WebSocket für Real-time Progress

### Phase 5: Frontend
**Dateien:** `frontend/src/**`

1. Vite + React + TypeScript Setup
2. ShadCN-UI Komponenten installieren
3. Such-Interface:
   - SearchBar mit Debouncing
   - Filter (Dateityp, Datum, Sprache)
   - ResultCard mit Highlighting
   - Kontext-Anzeige (vor/nach)
4. Dokument-Ansicht mit Link zum Original
5. Index-Dashboard mit Progress-Anzeige
6. Statistik-Seite

### Phase 6: File-Watching & Optimierungen
**Dateien:** `watch_service.py`, Optimierungen

1. Watchdog für automatische Indexierung
2. Debouncing (2 Sekunden nach letztem Event)
3. Inkrementelle Updates (Hash-Vergleich)
4. Performance-Tuning:
   - Batch-Größen optimieren
   - Memory Management (gc.collect, MPS cache)

---

## Kritische Dateien (erste Implementierung)

### 1. `backend/app/core/embedding.py`
```python
import torch
from sentence_transformers import SentenceTransformer

class EmbeddingEngine:
    def __init__(self, model_name: str = "intfloat/multilingual-e5-base"):
        # Detect best device for Apple Silicon
        if torch.backends.mps.is_available():
            self.device = "mps"
        elif torch.cuda.is_available():
            self.device = "cuda"
        else:
            self.device = "cpu"

        self.model = SentenceTransformer(model_name, device=self.device)

    def embed_query(self, query: str) -> list[float]:
        # E5 models require "query:" prefix
        prefixed = f"query: {query}"
        return self.model.encode(prefixed, convert_to_numpy=True).tolist()

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        # E5 models require "passage:" prefix
        prefixed = [f"passage: {t}" for t in texts]

        embeddings = self.model.encode(
            prefixed,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        return embeddings.tolist()
```

### 2. `backend/app/core/chunker.py`
- Rekursive semantische Chunking-Logik
- Token-Zählung mit tiktoken
- Overlap-Handling

### 3. `backend/app/services/search_service.py`
- Orchestrierung: Embed → ChromaDB → BM25 → RRF → Rerank

### 4. `backend/app/extractors/pdf_extractor.py`
- PyMuPDF Text-Extraktion
- Metadaten (Seiten, Titel, Autor)

---

## Dependencies

### Backend (pyproject.toml)
```toml
[project]
name = "serendipy"
version = "0.1.0"
description = "Local semantic search for documents"
requires-python = ">=3.11"

dependencies = [
    # Web Framework
    "fastapi>=0.109.0",
    "uvicorn[standard]>=0.27.0",
    "websockets>=12.0",
    "python-multipart>=0.0.6",

    # ML & Embeddings
    "sentence-transformers>=2.3.0",
    "torch>=2.1.0",
    "transformers>=4.36.0",

    # Vector Store
    "chromadb>=0.4.22",

    # BM25
    "rank-bm25>=0.2.2",

    # Document Processing
    "pymupdf>=1.23.0",
    "pdfplumber>=0.10.0",
    "ebooklib>=0.18",
    "pandas>=2.1.0",
    "python-markdown>=3.5.0",

    # Text Processing
    "nltk>=3.8.1",
    "langdetect>=1.0.9",
    "tiktoken>=0.5.0",

    # File Watching
    "watchdog>=3.0.0",

    # Database
    "sqlalchemy>=2.0.0",
    "aiosqlite>=0.19.0",

    # Utilities
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "python-dotenv>=1.0.0",
    "httpx>=0.26.0",
    "tenacity>=8.2.0",
    "structlog>=24.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "httpx>=0.26.0",
    "ruff>=0.1.0",
    "mypy>=1.8.0",
    "pre-commit>=3.6.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### Frontend (package.json)
```json
{
  "name": "serendipy-frontend",
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint . --ext ts,tsx"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.21.0",
    "@tanstack/react-query": "^5.17.0",
    "axios": "^1.6.0",
    "zustand": "^4.4.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.2.0",
    "lucide-react": "^0.303.0",
    "@radix-ui/react-dialog": "^1.0.5",
    "@radix-ui/react-dropdown-menu": "^2.0.6",
    "@radix-ui/react-select": "^2.0.0",
    "@radix-ui/react-slot": "^1.0.2",
    "@radix-ui/react-tabs": "^1.0.4",
    "@radix-ui/react-toast": "^1.1.5",
    "date-fns": "^3.2.0",
    "react-hook-form": "^7.49.0",
    "zod": "^3.22.0",
    "@hookform/resolvers": "^3.3.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@vitejs/plugin-react": "^4.2.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0",
    "tailwindcss": "^3.4.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "eslint": "^8.56.0",
    "@typescript-eslint/eslint-plugin": "^6.18.0",
    "@typescript-eslint/parser": "^6.18.0"
  }
}
```

---

## Antworten auf Zusatzfragen

### 1. Chunking-Strategie
- **Chunk-Größe:** 512 Tokens (optimal für E5-Modelle)
- **Overlap:** 128 Tokens (25%) - verhindert Informationsverlust an Grenzen
- **Methode:** Semantisch-rekursiv (Headers → Paragraphen → Sätze)
- **Warum nicht feste Token-Anzahl?** Semantische Einheiten bleiben intakt

### 2. Metadaten
```python
{
    "chunk_id": "uuid",
    "document_id": "uuid",
    "file_path": "/path/to/doc.pdf",
    "file_name": "doc.pdf",
    "file_type": "pdf",
    "file_hash": "sha256:...",
    "chunk_index": 5,
    "total_chunks": 23,
    "page_number": 3,
    "section_header": "2.1 Methodology",
    "char_start": 4500,
    "char_end": 6200,
    "token_count": 487,
    "language": "de",
    "is_table": false,
    "is_code": false,
    "created_at": "2026-01-11T14:00:00Z",
    "modified_at": "2026-01-11T14:00:00Z"
}
```

### 3. Reranking
**Ja, lohnt sich.** Bei 500-1000 Dokumenten (~10K Chunks):
- Reranking von 20 Kandidaten: ~200ms extra
- Qualitätsverbesserung: 10-20% bessere Relevanz
- Modell: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (multilingual)

### 4. Updates/Change Detection
**Empfehlung: Hash + Timestamp**
```python
def needs_reindex(path, stored):
    # Schneller Check: mtime + size unverändert?
    if current.mtime == stored.mtime and current.size == stored.size:
        return False
    # Langsamer Check: Hash vergleichen
    return compute_hash(path) != stored.hash
```

### 5. Hybrid Search
**Ja, unbedingt implementieren.** BM25 ist wichtig für:
- Exakte Fachbegriffe ("BERT", "Transformer", "Backpropagation")
- Abkürzungen und Eigennamen
- Kombiniert mit semantischer Suche via Reciprocal Rank Fusion (RRF)

---

## API-Design

### Such-Endpoints

```
POST /api/v1/search
Request:
{
    "query": "machine learning optimization",
    "top_k": 10,
    "search_type": "hybrid",  // "semantic" | "keyword" | "hybrid"
    "rerank": true,
    "filters": {
        "file_types": ["pdf", "md"],
        "date_from": "2024-01-01",
        "language": null
    },
    "include_context": true
}

Response:
{
    "query": "machine learning optimization",
    "total_results": 47,
    "took_ms": 234,
    "results": [
        {
            "chunk_id": "uuid",
            "document_id": "uuid",
            "file_name": "paper.pdf",
            "file_path": "/docs/paper.pdf",
            "content": "The optimization algorithm...",
            "context_before": "Previous paragraph...",
            "context_after": "Following paragraph...",
            "score": 0.89,
            "page_number": 5,
            "section_header": "3. Methods"
        }
    ]
}
```

### Index-Endpoints

```
POST /api/v1/index
Request:
{
    "paths": ["/path/to/folder"],
    "recursive": true,
    "force_reindex": false
}

GET /api/v1/index/status/{job_id}
Response:
{
    "job_id": "uuid",
    "status": "processing",
    "progress": {
        "total_files": 150,
        "processed": 45,
        "failed": 2,
        "current_file": "document.pdf"
    }
}
```

---

## Datenfluss

```
┌─────────────────────────────────────────────────────────────────┐
│                        INDEXIERUNG                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  PDF/MD/EPUB  →  Extraktor  →  Chunker  →  Embedder  →  ChromaDB │
│       │              │            │           │            │     │
│       ▼              ▼            ▼           ▼            ▼     │
│  Datei lesen    Text+Meta    512 Token   E5-base      Vektor +   │
│                 extrahieren  Chunks     768-dim       Metadaten  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                          SUCHE                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Query  →  Embed  →  Parallel Search  →  RRF Fusion  →  Rerank  │
│    │         │            │                  │            │      │
│    ▼         ▼            ▼                  ▼            ▼      │
│  "ML..."  query:     ChromaDB(50)      Merge+Score   Cross-Enc  │
│           prefix     BM25(50)          Rankings      Top 10     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Performance-Erwartungen (M1/M2, 16GB RAM)

| Operation | Zeit | Anmerkung |
|-----------|------|-----------|
| PDF Extraktion (10 Seiten) | ~500ms | PyMuPDF |
| Chunking (1000 Tokens) | ~10ms | Pro Chunk |
| Embedding (Batch 32) | ~800ms | ~25ms/Chunk |
| ChromaDB Query | ~50ms | Top 50 |
| BM25 Query | ~20ms | 10K Docs |
| Cross-Encoder Rerank (20) | ~200ms | MiniLM |
| **Gesamte Such-Pipeline** | **~400ms** | Hybrid+Rerank |

---

## Startup-Scripts

### scripts/setup.sh
```bash
#!/bin/bash
set -e

echo "Setting up Serendipy..."

# Backend
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"

# Download models
python -c "
from sentence_transformers import SentenceTransformer, CrossEncoder
print('Downloading E5-base...')
SentenceTransformer('intfloat/multilingual-e5-base')
print('Downloading cross-encoder...')
CrossEncoder('cross-encoder/mmarco-mMiniLMv2-L12-H384-v1')
"

# NLTK data
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"

cd ..

# Frontend
cd frontend
npm install
cd ..

mkdir -p data/chroma
echo "Setup complete!"
```

### scripts/start.sh
```bash
#!/bin/bash

echo "Starting Serendipy..."

# Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Frontend
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo "API Docs: http://localhost:8000/docs"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
```

---

## Verifikation & Testing

### Unit Tests
```bash
cd backend
pytest tests/ -v
```

### API testen
```bash
# Health Check
curl http://localhost:8000/api/v1/health

# Suche
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning", "top_k": 5}'
```

### Performance-Benchmark
```bash
python scripts/benchmark.py
```

---

## Nächste Schritte

1. [ ] Backend-Projekt mit pyproject.toml aufsetzen
2. [ ] Core-Module implementieren (embedding.py, chunker.py)
3. [ ] Extractors implementieren (PDF zuerst)
4. [ ] ChromaDB-Integration
5. [ ] Such-Logik
6. [ ] FastAPI-Endpoints
7. [ ] Frontend-Setup
8. [ ] Integration & Testing
