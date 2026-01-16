"""Admin API endpoints for stats, health, and configuration."""

import asyncio

import chromadb

from fastapi import APIRouter

from app.config import settings
from app.core.bm25_index import get_bm25_index
from app.core.embedding import get_embedding_engine
from app.core.vector_store import get_vector_store
from app.models.index import ConfigUpdateRequest, HealthResponse, StatsResponse
from app.services.index_service import get_index_service

router = APIRouter(tags=["admin"])


@router.get("/stats", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    """
    Get system statistics.

    Returns document counts, index sizes, and configuration info.
    """
    def compute_stats():
        vector_store = get_vector_store()
        bm25_index = get_bm25_index()
        index_service = get_index_service()
        embedding_engine = get_embedding_engine()

        vector_stats = vector_store.get_stats()
        index_stats = index_service.get_stats()

        # Calculate index size (approximate)
        import os
        from pathlib import Path

        chroma_path = Path(settings.chroma_dir)
        index_size_bytes = sum(
            f.stat().st_size for f in chroma_path.rglob("*") if f.is_file()
        ) if chroma_path.exists() else 0

        bm25_path = Path(settings.bm25_index_path)
        if bm25_path.exists():
            index_size_bytes += bm25_path.stat().st_size

        # Get file type and language distribution
        results = vector_store.get(limit=100000)
        file_types: dict[str, int] = {}
        languages: dict[str, int] = {}

        seen_docs = set()
        for i, chunk_id in enumerate(results["ids"]):
            metadata = results["metadatas"][i] if results["metadatas"] else {}
            doc_id = metadata.get("document_id", "")

            if doc_id not in seen_docs:
                seen_docs.add(doc_id)

                file_type = metadata.get("file_type", "unknown")
                file_types[file_type] = file_types.get(file_type, 0) + 1

                language = metadata.get("language", "unknown")
                if language:
                    languages[language] = languages.get(language, 0) + 1

        return StatsResponse(
            total_documents=len(seen_docs),
            total_chunks=vector_stats["total_chunks"],
            index_size_mb=round(index_size_bytes / (1024 * 1024), 2),
            file_types=file_types,
            languages=languages,
            last_indexed=None,  # TODO: track this
            embedding_model=embedding_engine.model_name,
            chroma_version=chromadb.__version__,
        )

    # Run stats computation in background thread to avoid blocking
    return await asyncio.to_thread(compute_stats)


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Check system health.

    Returns status of each component.
    """
    def check_health():
        components = {}
        overall_status = "healthy"

        # Check vector store
        try:
            vector_store = get_vector_store()
            vector_store.count()
            components["database"] = "ok"
        except Exception as e:
            components["database"] = f"error: {str(e)[:50]}"
            overall_status = "degraded"

        # Check embedding model
        try:
            engine = get_embedding_engine()
            # Quick test
            engine.embed_query("test")
            components["embedding_model"] = "ok"
        except Exception as e:
            components["embedding_model"] = f"error: {str(e)[:50]}"
            overall_status = "degraded"

        # Check BM25 index
        try:
            bm25 = get_bm25_index()
            bm25.count()
            components["bm25_index"] = "ok"
        except Exception as e:
            components["bm25_index"] = f"error: {str(e)[:50]}"
            overall_status = "degraded"

        # Check file system
        try:
            settings.ensure_directories()
            components["file_system"] = "ok"
        except Exception as e:
            components["file_system"] = f"error: {str(e)[:50]}"
            overall_status = "unhealthy"

        return HealthResponse(
            status=overall_status,
            components=components,
        )

    # Run health checks in background thread
    return await asyncio.to_thread(check_health)


@router.post("/config")
async def update_config(request: ConfigUpdateRequest) -> dict:
    """
    Update runtime configuration.

    Note: Some settings may require restart to take effect.
    """
    updates = {}

    if request.watch_paths is not None:
        settings.watch_paths = ",".join(request.watch_paths)
        updates["watch_paths"] = request.watch_paths

    if request.auto_index is not None:
        settings.auto_index = request.auto_index
        updates["auto_index"] = request.auto_index

    if request.chunk_size is not None:
        settings.chunk_size = request.chunk_size
        updates["chunk_size"] = request.chunk_size

    if request.chunk_overlap is not None:
        settings.chunk_overlap = request.chunk_overlap
        updates["chunk_overlap"] = request.chunk_overlap

    return {
        "status": "updated",
        "changes": updates,
        "note": "Some changes may require restart",
    }


@router.get("/config")
async def get_config() -> dict:
    """Get current configuration."""
    return {
        "watch_paths": settings.watch_paths_list,
        "auto_index": settings.auto_index,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "embedding_model": settings.embedding_model,
        "use_hybrid_search": settings.use_hybrid_search,
        "use_reranking": settings.use_reranking,
        "supported_extensions": list(settings.supported_extensions_set),
    }
