"""Semantic-aware text chunker with overlap support."""

import logging
import re
import uuid
from dataclasses import dataclass, field
from typing import Any

import tiktoken

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """A chunk of text with metadata."""

    chunk_id: str
    document_id: str
    text: str
    chunk_index: int
    total_chunks: int = 0  # Set after all chunks created
    token_count: int = 0
    char_start: int = 0
    char_end: int = 0
    page_number: int | None = None
    section_header: str = ""
    is_table: bool = False
    is_code: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "text": self.text,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
            "token_count": self.token_count,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "page_number": self.page_number,
            "section_header": self.section_header,
            "is_table": self.is_table,
            "is_code": self.is_code,
            **self.metadata,
        }


class SemanticChunker:
    """
    Semantic-aware chunker that respects document structure.

    Chunking Strategy:
    1. Split on structural boundaries (headers, pages)
    2. Split on semantic boundaries (paragraphs, sentences)
    3. Never split mid-sentence
    4. Add overlap from previous chunk

    Configuration:
    - chunk_size: Target token count (default: 512)
    - chunk_overlap: Overlap tokens (default: 128)
    - min_chunk_size: Minimum tokens (default: 100)
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        min_chunk_size: int | None = None,
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self.min_chunk_size = min_chunk_size or settings.min_chunk_size

        # Initialize tokenizer (cl100k_base is used by many models)
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            logger.warning("Failed to load tiktoken, falling back to simple tokenizer")
            self.tokenizer = None

    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        # Fallback: rough estimate (1 token ≈ 4 chars for English)
        return len(text) // 4

    def chunk_document(
        self,
        text: str,
        document_id: str,
        pages: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> list[Chunk]:
        """
        Chunk a document into semantic units.

        Args:
            text: Full document text
            document_id: Unique document identifier
            pages: Optional page/section information from extractor
            metadata: Additional metadata to include in chunks

        Returns:
            List of Chunk objects
        """
        metadata = metadata or {}

        # If we have page information, chunk by page first
        if pages:
            return self._chunk_with_pages(text, document_id, pages, metadata)

        # Otherwise, use text-based chunking
        return self._chunk_text(text, document_id, metadata)

    def _chunk_with_pages(
        self,
        text: str,
        document_id: str,
        pages: list[dict[str, Any]],
        metadata: dict[str, Any],
    ) -> list[Chunk]:
        """Chunk document using page/section information."""
        all_chunks: list[Chunk] = []
        chunk_index = 0

        for page in pages:
            page_text = page.get("text", "")
            if not page_text.strip():
                continue

            page_number = page.get("page_number")
            section_header = page.get("header", page.get("title", ""))
            char_start_offset = page.get("char_start", 0)

            # Chunk this page/section
            page_chunks = self._chunk_text_internal(
                page_text,
                document_id,
                chunk_index,
                metadata,
                page_number=page_number,
                section_header=section_header,
                char_start_offset=char_start_offset,
            )

            all_chunks.extend(page_chunks)
            chunk_index += len(page_chunks)

        # Update total_chunks
        for chunk in all_chunks:
            chunk.total_chunks = len(all_chunks)

        return all_chunks

    def _chunk_text(
        self,
        text: str,
        document_id: str,
        metadata: dict[str, Any],
    ) -> list[Chunk]:
        """Chunk plain text without page information."""
        chunks = self._chunk_text_internal(text, document_id, 0, metadata)

        # Update total_chunks
        for chunk in chunks:
            chunk.total_chunks = len(chunks)

        return chunks

    def _chunk_text_internal(
        self,
        text: str,
        document_id: str,
        start_index: int,
        metadata: dict[str, Any],
        page_number: int | None = None,
        section_header: str = "",
        char_start_offset: int = 0,
    ) -> list[Chunk]:
        """Internal chunking logic."""
        if not text.strip():
            return []

        # Split into semantic units (paragraphs, then sentences)
        units = self._split_into_units(text)

        chunks: list[Chunk] = []
        current_text_parts: list[str] = []
        current_tokens = 0
        current_char_start = char_start_offset
        previous_overlap_text = ""
        chunk_index = start_index

        for unit in units:
            unit_tokens = self.count_tokens(unit)

            # Check if unit itself is too large
            if unit_tokens > self.chunk_size:
                # Flush current chunk if we have content
                if current_text_parts:
                    chunk = self._create_chunk(
                        document_id=document_id,
                        text=previous_overlap_text + "".join(current_text_parts),
                        chunk_index=chunk_index,
                        char_start=current_char_start,
                        page_number=page_number,
                        section_header=section_header,
                        metadata=metadata,
                    )
                    chunks.append(chunk)
                    previous_overlap_text = self._get_overlap_text(
                        "".join(current_text_parts)
                    )
                    chunk_index += 1
                    current_text_parts = []
                    current_tokens = 0

                # Split large unit by sentences
                sub_chunks = self._split_large_unit(
                    unit,
                    document_id,
                    chunk_index,
                    page_number,
                    section_header,
                    current_char_start,
                    metadata,
                    previous_overlap_text,
                )
                chunks.extend(sub_chunks)
                chunk_index += len(sub_chunks)

                if sub_chunks:
                    previous_overlap_text = self._get_overlap_text(sub_chunks[-1].text)

                current_char_start += len(unit)
                continue

            # Check if adding this unit would exceed chunk size
            if current_tokens + unit_tokens > self.chunk_size and current_text_parts:
                # Create chunk from current content
                chunk = self._create_chunk(
                    document_id=document_id,
                    text=previous_overlap_text + "".join(current_text_parts),
                    chunk_index=chunk_index,
                    char_start=current_char_start,
                    page_number=page_number,
                    section_header=section_header,
                    metadata=metadata,
                )
                chunks.append(chunk)

                # Prepare overlap for next chunk
                previous_overlap_text = self._get_overlap_text("".join(current_text_parts))

                chunk_index += 1
                current_char_start += len("".join(current_text_parts))
                current_text_parts = []
                current_tokens = 0

            current_text_parts.append(unit)
            current_tokens += unit_tokens

        # Handle remaining content
        if current_text_parts:
            remaining_text = previous_overlap_text + "".join(current_text_parts)
            remaining_tokens = self.count_tokens(remaining_text)

            # If too small and we have previous chunks, merge with last chunk
            if remaining_tokens < self.min_chunk_size and chunks:
                last_chunk = chunks[-1]
                merged_text = last_chunk.text + "".join(current_text_parts)

                # Only merge if result isn't too large
                if self.count_tokens(merged_text) <= self.chunk_size * 1.2:
                    last_chunk.text = merged_text
                    last_chunk.token_count = self.count_tokens(merged_text)
                    last_chunk.char_end = current_char_start + len("".join(current_text_parts))
                else:
                    # Create new chunk anyway
                    chunk = self._create_chunk(
                        document_id=document_id,
                        text=remaining_text,
                        chunk_index=chunk_index,
                        char_start=current_char_start,
                        page_number=page_number,
                        section_header=section_header,
                        metadata=metadata,
                    )
                    chunks.append(chunk)
            else:
                chunk = self._create_chunk(
                    document_id=document_id,
                    text=remaining_text,
                    chunk_index=chunk_index,
                    char_start=current_char_start,
                    page_number=page_number,
                    section_header=section_header,
                    metadata=metadata,
                )
                chunks.append(chunk)

        return chunks

    def _split_into_units(self, text: str) -> list[str]:
        """Split text into semantic units (paragraphs or sentences)."""
        # First split by double newlines (paragraphs)
        paragraphs = re.split(r"\n\n+", text)

        units = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # Check if paragraph is small enough
            if self.count_tokens(para) <= self.chunk_size // 2:
                units.append(para + "\n\n")
            else:
                # Split into sentences
                sentences = self._split_into_sentences(para)
                units.extend(sentences)

        return units

    def _split_into_sentences(self, text: str) -> list[str]:
        """Split text into sentences."""
        # Simple sentence splitting - handles common cases
        # Pattern: split on .!? followed by space and capital letter
        sentence_pattern = r"(?<=[.!?])\s+(?=[A-ZÄÖÜ])"
        sentences = re.split(sentence_pattern, text)

        result = []
        for sent in sentences:
            sent = sent.strip()
            if sent:
                result.append(sent + " ")

        return result

    def _split_large_unit(
        self,
        text: str,
        document_id: str,
        start_index: int,
        page_number: int | None,
        section_header: str,
        char_start: int,
        metadata: dict[str, Any],
        previous_overlap: str,
    ) -> list[Chunk]:
        """Split a unit that's too large into smaller chunks."""
        sentences = self._split_into_sentences(text)
        chunks = []
        current_parts = []
        current_tokens = self.count_tokens(previous_overlap)
        chunk_index = start_index
        current_char_start = char_start
        overlap_text = previous_overlap

        for sent in sentences:
            sent_tokens = self.count_tokens(sent)

            if current_tokens + sent_tokens > self.chunk_size and current_parts:
                chunk = self._create_chunk(
                    document_id=document_id,
                    text=overlap_text + "".join(current_parts),
                    chunk_index=chunk_index,
                    char_start=current_char_start,
                    page_number=page_number,
                    section_header=section_header,
                    metadata=metadata,
                )
                chunks.append(chunk)

                overlap_text = self._get_overlap_text("".join(current_parts))
                chunk_index += 1
                current_char_start += len("".join(current_parts))
                current_parts = []
                current_tokens = self.count_tokens(overlap_text)

            current_parts.append(sent)
            current_tokens += sent_tokens

        if current_parts:
            chunk = self._create_chunk(
                document_id=document_id,
                text=overlap_text + "".join(current_parts),
                chunk_index=chunk_index,
                char_start=current_char_start,
                page_number=page_number,
                section_header=section_header,
                metadata=metadata,
            )
            chunks.append(chunk)

        return chunks

    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from end of chunk for next chunk."""
        if not text or self.chunk_overlap <= 0:
            return ""

        # Get last N tokens worth of text
        words = text.split()
        overlap_words = []
        token_count = 0

        for word in reversed(words):
            word_tokens = self.count_tokens(word)
            if token_count + word_tokens > self.chunk_overlap:
                break
            overlap_words.insert(0, word)
            token_count += word_tokens

        if overlap_words:
            return " ".join(overlap_words) + " "
        return ""

    def _create_chunk(
        self,
        document_id: str,
        text: str,
        chunk_index: int,
        char_start: int,
        page_number: int | None,
        section_header: str,
        metadata: dict[str, Any],
    ) -> Chunk:
        """Create a Chunk object."""
        # Detect special content
        is_code = "```" in text or bool(re.search(r"^\s{4,}\S", text, re.MULTILINE))
        is_table = "|" in text and "---" in text

        return Chunk(
            chunk_id=str(uuid.uuid4()),
            document_id=document_id,
            text=text.strip(),
            chunk_index=chunk_index,
            token_count=self.count_tokens(text),
            char_start=char_start,
            char_end=char_start + len(text),
            page_number=page_number,
            section_header=section_header,
            is_table=is_table,
            is_code=is_code,
            metadata=metadata,
        )
