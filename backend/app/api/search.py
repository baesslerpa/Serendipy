"""Search API endpoints."""

from fastapi import APIRouter, HTTPException

from app.models.search import (
    SearchRequest,
    SearchResponse,
    SimilarRequest,
    SimilarResponse,
)
from app.services.search_service import get_search_service

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search(request: SearchRequest) -> SearchResponse:
    """
    Search for documents.

    Supports semantic, keyword, and hybrid search modes.
    Results can be reranked using a cross-encoder for better relevance.
    """
    service = get_search_service()
    return service.search(request)


@router.post("/similar", response_model=SimilarResponse)
async def find_similar(request: SimilarRequest) -> SimilarResponse:
    """
    Find documents similar to a given document or chunk.

    Useful for discovering related content and connections between documents.
    """
    service = get_search_service()

    try:
        return service.find_similar(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
