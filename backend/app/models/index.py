"""Indexing request and response models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class IndexRequest(BaseModel):
    """Request to index documents."""

    paths: list[str] = Field(..., min_length=1, description="Paths to index")
    recursive: bool = Field(default=True, description="Scan directories recursively")
    force_reindex: bool = Field(default=False, description="Force re-indexing")


class IndexProgress(BaseModel):
    """Progress information for indexing job."""

    total_files: int
    processed: int
    failed: int
    current_file: str = ""


class IndexError(BaseModel):
    """Error information for failed file."""

    file: str
    error: str


class IndexStatus(BaseModel):
    """Status of an indexing job."""

    job_id: str
    status: Literal["queued", "processing", "completed", "failed"]
    progress: IndexProgress
    errors: list[IndexError] = Field(default_factory=list)
    started_at: datetime | None = None
    completed_at: datetime | None = None


class IndexResponse(BaseModel):
    """Response when starting an index job."""

    job_id: str
    status: str
    files_queued: int


class ReindexRequest(BaseModel):
    """Request to reindex specific documents."""

    document_ids: list[str] | None = Field(
        default=None, description="Document IDs to reindex (None = all)"
    )
    force: bool = Field(default=True, description="Force re-indexing")


class StatsResponse(BaseModel):
    """System statistics response."""

    total_documents: int
    total_chunks: int
    index_size_mb: float
    file_types: dict[str, int]
    languages: dict[str, int]
    last_indexed: datetime | None
    embedding_model: str
    chroma_version: str


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy", "degraded", "unhealthy"]
    components: dict[str, str]


class ConfigUpdateRequest(BaseModel):
    """Request to update configuration."""

    watch_paths: list[str] | None = None
    auto_index: bool | None = None
    chunk_size: int | None = Field(default=None, ge=100, le=2000)
    chunk_overlap: int | None = Field(default=None, ge=0, le=500)
