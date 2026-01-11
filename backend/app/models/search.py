"""Search request and response models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    """Filters for search queries."""

    file_types: list[str] | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    language: str | None = None


class SearchRequest(BaseModel):
    """Search request model."""

    query: str = Field(..., min_length=1, description="Search query")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of results")
    search_type: Literal["semantic", "keyword", "hybrid"] = Field(
        default="hybrid", description="Type of search"
    )
    rerank: bool = Field(default=True, description="Whether to rerank results")
    filters: SearchFilters | None = Field(default=None, description="Search filters")
    include_context: bool = Field(
        default=True, description="Include surrounding context"
    )


class SearchResult(BaseModel):
    """Single search result."""

    chunk_id: str
    document_id: str
    file_name: str
    file_path: str
    content: str
    context_before: str = ""
    context_after: str = ""
    score: float
    semantic_score: float | None = None
    bm25_score: float | None = None
    rerank_score: float | None = None
    page_number: int | None = None
    section_header: str = ""
    highlights: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    """Search response model."""

    query: str
    total_results: int
    took_ms: int
    results: list[SearchResult]


class SimilarRequest(BaseModel):
    """Request for finding similar documents."""

    document_id: str = Field(..., description="Source document ID")
    chunk_id: str | None = Field(default=None, description="Specific chunk ID")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of results")
    exclude_same_document: bool = Field(
        default=True, description="Exclude chunks from same document"
    )


class SimilarResponse(BaseModel):
    """Response for similar documents."""

    source_document: str
    source_chunk_id: str | None = None
    similar_documents: list[SearchResult]
