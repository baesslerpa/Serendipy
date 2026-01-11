"""Document and chunk data models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ChunkMetadata(BaseModel):
    """Metadata for a document chunk."""

    chunk_id: str
    document_id: str
    file_path: str
    file_name: str
    file_type: str
    chunk_index: int
    total_chunks: int = 0
    token_count: int = 0
    char_start: int = 0
    char_end: int = 0
    page_number: int | None = None
    section_header: str = ""
    language: str | None = None
    is_table: bool = False
    is_code: bool = False


class DocumentMetadata(BaseModel):
    """Metadata for a document."""

    document_id: str
    file_path: str
    file_name: str
    file_type: str
    file_hash: str
    file_size: int = 0
    page_count: int = 0
    chunk_count: int = 0
    language: str | None = None
    title: str = ""
    author: str = ""
    created_at: datetime = Field(default_factory=datetime.now)
    modified_at: datetime = Field(default_factory=datetime.now)
    indexed_at: datetime = Field(default_factory=datetime.now)
    extra_metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentInfo(BaseModel):
    """Document information for API responses."""

    document_id: str
    file_name: str
    file_path: str
    file_type: str
    page_count: int
    chunk_count: int
    title: str = ""
    author: str = ""
    language: str | None = None
    indexed_at: datetime


class ChunkInfo(BaseModel):
    """Chunk information for API responses."""

    chunk_id: str
    document_id: str
    file_name: str
    file_path: str
    content: str
    page_number: int | None = None
    section_header: str = ""
    chunk_index: int = 0
    total_chunks: int = 0
