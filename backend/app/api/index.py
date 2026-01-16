"""Indexing API endpoints."""

import asyncio

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.models.index import (
    IndexRequest,
    IndexResponse,
    IndexStatus,
    ReindexRequest,
)
from app.services.index_service import get_index_service

router = APIRouter(prefix="/index", tags=["index"])


@router.post("", response_model=IndexResponse)
async def start_indexing(
    request: IndexRequest,
    background_tasks: BackgroundTasks,
) -> IndexResponse:
    """
    Start indexing documents from specified paths.

    The indexing runs in a background thread, allowing the API
    to remain responsive to other requests.
    """
    service = get_index_service()

    # Create job and discover files (fast operation)
    job_id, files = service.start_index_job(
        paths=request.paths,
        recursive=request.recursive,
        force=request.force_reindex,
    )

    if not files:
        raise HTTPException(
            status_code=400,
            detail="No supported files found in specified paths",
        )

    # Execute indexing in background thread
    async def run_indexing():
        await asyncio.to_thread(
            service.execute_index_job,
            job_id,
            files,
            request.force_reindex,
        )

    # Start background task
    asyncio.create_task(run_indexing())

    return IndexResponse(
        job_id=job_id,
        status="processing",
        files_queued=len(files),
    )


@router.get("/status/{job_id}", response_model=IndexStatus)
async def get_index_status(job_id: str) -> IndexStatus:
    """Get status of an indexing job."""
    service = get_index_service()
    status = service.get_job_status(job_id)

    if not status:
        raise HTTPException(status_code=404, detail="Job not found")

    return status


@router.post("/reindex")
async def reindex(request: ReindexRequest) -> dict:
    """
    Reindex specific documents or all documents.

    Use this to force re-indexing after making changes to
    chunking or embedding settings.
    """
    service = get_index_service()

    if request.document_ids:
        # Reindex specific documents
        # This would require tracking file paths by document ID
        return {"status": "not_implemented", "message": "Specific document reindexing not yet implemented"}

    # Rebuild BM25 index in background thread
    await asyncio.to_thread(service.rebuild_bm25_index)

    return {"status": "completed", "message": "BM25 index rebuilt"}
