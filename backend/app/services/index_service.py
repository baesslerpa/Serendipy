"""Document indexing service."""

import hashlib
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from langdetect import detect
from langdetect.lang_detect_exception import LangDetectException

from app.config import settings
from app.core.bm25_index import get_bm25_index
from app.core.chunker import SemanticChunker
from app.core.embedding import get_embedding_engine
from app.core.vector_store import get_vector_store
from app.extractors.base import BaseExtractor, ExtractionResult
from app.extractors.csv_extractor import CSVExtractor
from app.extractors.epub_extractor import EPUBExtractor
from app.extractors.markdown_extractor import MarkdownExtractor
from app.extractors.pdf_extractor import PDFExtractor
from app.models.index import IndexProgress, IndexStatus

logger = logging.getLogger(__name__)


class IndexService:
    """
    Service for indexing documents.

    Handles:
    - File discovery and filtering
    - Text extraction
    - Chunking
    - Embedding generation
    - Storage in vector DB and BM25 index
    - Change detection for incremental updates
    """

    def __init__(self):
        self.embedding_engine = get_embedding_engine()
        self.vector_store = get_vector_store()
        self.bm25_index = get_bm25_index()
        self.chunker = SemanticChunker()

        # Initialize extractors
        self.extractors: list[BaseExtractor] = [
            PDFExtractor(),
            MarkdownExtractor(),
            EPUBExtractor(),
            CSVExtractor(),
        ]

        # Track indexed files (file_path -> file_hash)
        self._file_hashes: dict[str, str] = {}
        self._document_ids: dict[str, str] = {}  # file_path -> document_id

        # Active indexing jobs
        self._jobs: dict[str, IndexStatus] = {}

    def get_extractor(self, file_path: Path) -> BaseExtractor | None:
        """Get appropriate extractor for file type."""
        for extractor in self.extractors:
            if extractor.can_extract(file_path):
                return extractor
        return None

    def compute_file_hash(self, file_path: Path) -> str:
        """Compute SHA-256 hash of file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def needs_indexing(self, file_path: Path) -> bool:
        """Check if file needs (re)indexing."""
        path_str = str(file_path)

        if path_str not in self._file_hashes:
            return True

        current_hash = self.compute_file_hash(file_path)
        return current_hash != self._file_hashes[path_str]

    def discover_files(
        self,
        paths: list[str],
        recursive: bool = True,
    ) -> list[Path]:
        """
        Discover files to index from given paths.

        Args:
            paths: List of file or directory paths
            recursive: Whether to scan directories recursively

        Returns:
            List of file paths to index
        """
        files = []
        supported = settings.supported_extensions_set

        for path_str in paths:
            path = Path(path_str)

            if not path.exists():
                logger.warning(f"Path does not exist: {path}")
                continue

            if path.is_file():
                if path.suffix.lower() in supported:
                    files.append(path)
            elif path.is_dir():
                pattern = "**/*" if recursive else "*"
                for file_path in path.glob(pattern):
                    if file_path.is_file() and file_path.suffix.lower() in supported:
                        files.append(file_path)

        return files

    def index_file(
        self,
        file_path: Path,
        force: bool = False,
    ) -> dict[str, Any]:
        """
        Index a single file.

        Args:
            file_path: Path to file
            force: Force re-indexing even if unchanged

        Returns:
            Dict with indexing results
        """
        path_str = str(file_path)

        # Check if needs indexing
        if not force and not self.needs_indexing(file_path):
            return {"status": "skipped", "reason": "unchanged"}

        # Get extractor
        extractor = self.get_extractor(file_path)
        if not extractor:
            return {"status": "error", "error": "No extractor for file type"}

        # Extract text
        logger.info(f"Extracting text from {file_path}")
        result = extractor.extract(file_path)

        if not result.success:
            return {"status": "error", "error": result.error}

        # Generate document ID
        document_id = self._document_ids.get(path_str) or str(uuid.uuid4())

        # Remove old chunks if re-indexing
        if path_str in self._document_ids:
            self._remove_document(document_id)

        # Detect language
        language = self._detect_language(result.text)

        # Chunk document
        logger.debug(f"Chunking document: {file_path}")
        chunks = self.chunker.chunk_document(
            text=result.text,
            document_id=document_id,
            pages=result.pages,
            metadata={
                "file_path": path_str,
                "file_name": file_path.name,
                "file_type": result.file_type,
                "language": language,
            },
        )

        if not chunks:
            return {"status": "error", "error": "No chunks generated"}

        # Generate embeddings
        logger.debug(f"Generating embeddings for {len(chunks)} chunks")
        texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_engine.embed_documents(texts, show_progress=False)

        # Prepare data for storage
        chunk_ids = [chunk.chunk_id for chunk in chunks]
        metadatas = []

        for chunk in chunks:
            metadata = chunk.to_dict()
            metadata["file_path"] = path_str
            metadata["file_name"] = file_path.name
            metadata["file_type"] = result.file_type
            metadata["language"] = language
            metadatas.append(metadata)

        # Store in vector DB
        logger.debug("Storing in vector database")
        self.vector_store.upsert(
            ids=chunk_ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        # Update BM25 index
        logger.debug("Updating BM25 index")
        self.bm25_index.add(chunk_ids, texts)

        # Update tracking
        file_hash = self.compute_file_hash(file_path)
        self._file_hashes[path_str] = file_hash
        self._document_ids[path_str] = document_id

        return {
            "status": "success",
            "document_id": document_id,
            "chunks": len(chunks),
            "file_type": result.file_type,
        }

    def index_files(
        self,
        file_paths: list[Path],
        force: bool = False,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> dict[str, Any]:
        """
        Index multiple files.

        Args:
            file_paths: List of file paths
            force: Force re-indexing
            progress_callback: Callback(processed, total, current_file)

        Returns:
            Summary of indexing results
        """
        total = len(file_paths)
        processed = 0
        failed = 0
        errors = []

        for file_path in file_paths:
            if progress_callback:
                progress_callback(processed, total, str(file_path))

            try:
                result = self.index_file(file_path, force=force)

                if result["status"] == "error":
                    failed += 1
                    errors.append({"file": str(file_path), "error": result["error"]})

            except Exception as e:
                logger.error(f"Error indexing {file_path}: {e}")
                failed += 1
                errors.append({"file": str(file_path), "error": str(e)})

            processed += 1

        return {
            "total": total,
            "processed": processed,
            "failed": failed,
            "errors": errors,
        }

    def start_index_job(
        self,
        paths: list[str],
        recursive: bool = True,
        force: bool = False,
    ) -> tuple[str, list[Path]]:
        """
        Create an indexing job and prepare files.

        Args:
            paths: Paths to index
            recursive: Scan directories recursively
            force: Force re-indexing

        Returns:
            Tuple of (job_id, files_to_index)
        """
        job_id = str(uuid.uuid4())

        # Discover files
        files = self.discover_files(paths, recursive)

        # Create job status
        self._jobs[job_id] = IndexStatus(
            job_id=job_id,
            status="processing",
            progress=IndexProgress(
                total_files=len(files),
                processed=0,
                failed=0,
            ),
            started_at=datetime.now(),
        )

        return job_id, files

    def execute_index_job(
        self,
        job_id: str,
        files: list[Path],
        force: bool = False,
    ) -> None:
        """
        Execute the indexing job (blocking operation).

        This method is designed to be run in a background thread.

        Args:
            job_id: Job ID to update
            files: Files to index
            force: Force re-indexing
        """
        # Update progress callback
        def update_progress(processed: int, total: int, current_file: str):
            if job_id in self._jobs:
                self._jobs[job_id].progress.processed = processed
                self._jobs[job_id].progress.current_file = current_file

        # Index files
        result = self.index_files(files, force=force, progress_callback=update_progress)

        # Update job status
        if job_id in self._jobs:
            self._jobs[job_id].status = "completed"
            self._jobs[job_id].progress.processed = result["processed"]
            self._jobs[job_id].progress.failed = result["failed"]
            self._jobs[job_id].errors = [
                {"file": e["file"], "error": e["error"]} for e in result["errors"]
            ]
            self._jobs[job_id].completed_at = datetime.now()

    def get_job_status(self, job_id: str) -> IndexStatus | None:
        """Get status of an indexing job."""
        return self._jobs.get(job_id)

    def remove_document(self, document_id: str) -> bool:
        """
        Remove a document from the index.

        Args:
            document_id: Document ID to remove

        Returns:
            True if removed, False if not found
        """
        return self._remove_document(document_id)

    def _remove_document(self, document_id: str) -> bool:
        """Internal method to remove document."""
        # Get chunk IDs for this document
        results = self.vector_store.get(
            where={"document_id": document_id},
        )

        if not results["ids"]:
            return False

        chunk_ids = results["ids"]

        # Remove from vector store
        self.vector_store.delete(ids=chunk_ids)

        # Remove from BM25 index
        self.bm25_index.remove(set(chunk_ids))

        # Clean up tracking
        for path, doc_id in list(self._document_ids.items()):
            if doc_id == document_id:
                del self._document_ids[path]
                if path in self._file_hashes:
                    del self._file_hashes[path]
                break

        logger.info(f"Removed document {document_id} ({len(chunk_ids)} chunks)")
        return True

    def _detect_language(self, text: str) -> str | None:
        """Detect language of text."""
        try:
            # Use first 1000 chars for detection
            sample = text[:1000]
            return detect(sample)
        except LangDetectException:
            return None

    def get_stats(self) -> dict[str, Any]:
        """Get indexing statistics."""
        vector_stats = self.vector_store.get_stats()
        bm25_stats = self.bm25_index.get_stats()

        return {
            "total_documents": len(self._document_ids),
            "total_chunks": vector_stats["total_chunks"],
            "indexed_files": list(self._document_ids.keys()),
            "bm25_documents": bm25_stats["document_count"],
        }

    def rebuild_bm25_index(self) -> None:
        """Rebuild BM25 index from vector store."""
        logger.info("Rebuilding BM25 index...")

        # Get all documents from vector store
        results = self.vector_store.get(limit=100000)

        if results["ids"]:
            self.bm25_index.build(results["ids"], results["documents"])
            logger.info(f"BM25 index rebuilt with {len(results['ids'])} documents")
        else:
            self.bm25_index.reset()
            logger.info("BM25 index reset (no documents)")


# Singleton instance
_index_service: IndexService | None = None


def get_index_service() -> IndexService:
    """Get or create the singleton index service."""
    global _index_service
    if _index_service is None:
        _index_service = IndexService()
    return _index_service
