"""ChromaDB vector store wrapper."""

import logging
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB wrapper for storing and searching document embeddings.

    Provides:
    - Persistent storage
    - Metadata filtering
    - Batch operations
    - Collection management
    """

    COLLECTION_NAME = "serendipy_documents"

    def __init__(self, persist_directory: str | None = None):
        self.persist_directory = persist_directory or str(settings.chroma_dir)

        logger.info(f"Initializing ChromaDB at {self.persist_directory}")

        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},  # Use cosine similarity
        )

        logger.info(f"Collection '{self.COLLECTION_NAME}' has {self.collection.count()} items")

    def add(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """
        Add documents with embeddings to the store.

        Args:
            ids: Unique identifiers for each document
            embeddings: Embedding vectors
            documents: Document texts
            metadatas: Optional metadata for each document
        """
        if not ids:
            return

        # Clean metadata (ChromaDB only supports str, int, float, bool)
        if metadatas:
            metadatas = [self._clean_metadata(m) for m in metadatas]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        logger.debug(f"Added {len(ids)} documents to vector store")

    def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """
        Add or update documents in the store.

        Args:
            ids: Unique identifiers for each document
            embeddings: Embedding vectors
            documents: Document texts
            metadatas: Optional metadata for each document
        """
        if not ids:
            return

        # Clean metadata
        if metadatas:
            metadatas = [self._clean_metadata(m) for m in metadatas]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        logger.debug(f"Upserted {len(ids)} documents to vector store")

    def search(
        self,
        query_embedding: list[float],
        n_results: int = 10,
        where: dict[str, Any] | None = None,
        where_document: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            where: Metadata filter conditions
            where_document: Document content filter

        Returns:
            Dict with ids, distances, documents, metadatas
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            where_document=where_document,
            include=["documents", "metadatas", "distances"],
        )

        # Flatten results (query returns nested lists)
        return {
            "ids": results["ids"][0] if results["ids"] else [],
            "distances": results["distances"][0] if results["distances"] else [],
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
        }

    def get(
        self,
        ids: list[str] | None = None,
        where: dict[str, Any] | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """
        Get documents by ID or filter.

        Args:
            ids: Optional list of IDs to retrieve
            where: Optional metadata filter
            limit: Optional result limit

        Returns:
            Dict with ids, documents, metadatas
        """
        results = self.collection.get(
            ids=ids,
            where=where,
            limit=limit,
            include=["documents", "metadatas"],
        )

        return {
            "ids": results["ids"] or [],
            "documents": results["documents"] or [],
            "metadatas": results["metadatas"] or [],
        }

    def delete(
        self,
        ids: list[str] | None = None,
        where: dict[str, Any] | None = None,
    ) -> None:
        """
        Delete documents by ID or filter.

        Args:
            ids: Optional list of IDs to delete
            where: Optional metadata filter for deletion
        """
        if ids:
            self.collection.delete(ids=ids)
            logger.debug(f"Deleted {len(ids)} documents from vector store")
        elif where:
            self.collection.delete(where=where)
            logger.debug(f"Deleted documents matching filter from vector store")

    def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all chunks belonging to a document.

        Args:
            document_id: The document ID

        Returns:
            Number of chunks deleted
        """
        # Get all chunks for this document
        results = self.collection.get(
            where={"document_id": document_id},
            include=[],
        )

        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")
            return len(results["ids"])

        return 0

    def count(self) -> int:
        """Get total number of documents in the store."""
        return self.collection.count()

    def reset(self) -> None:
        """Delete all documents from the collection."""
        self.client.delete_collection(self.COLLECTION_NAME)
        self.collection = self.client.create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.warning("Vector store has been reset")

    def get_stats(self) -> dict[str, Any]:
        """Get statistics about the vector store."""
        count = self.collection.count()

        # Try to get unique document count
        try:
            results = self.collection.get(include=["metadatas"])
            unique_docs = set()
            for meta in results.get("metadatas", []) or []:
                if meta and "document_id" in meta:
                    unique_docs.add(meta["document_id"])
        except Exception:
            unique_docs = set()

        return {
            "total_chunks": count,
            "unique_documents": len(unique_docs),
            "collection_name": self.COLLECTION_NAME,
            "persist_directory": self.persist_directory,
        }

    def _clean_metadata(self, metadata: dict[str, Any]) -> dict[str, Any]:
        """Clean metadata for ChromaDB (only str, int, float, bool allowed)."""
        cleaned = {}
        for key, value in metadata.items():
            if value is None:
                continue
            if isinstance(value, (str, int, float, bool)):
                cleaned[key] = value
            elif isinstance(value, list):
                # Convert lists to comma-separated strings
                cleaned[key] = ",".join(str(v) for v in value)
            else:
                # Convert other types to string
                cleaned[key] = str(value)
        return cleaned


# Singleton instance for reuse
_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """Get or create the singleton vector store."""
    global _vector_store
    if _vector_store is None:
        settings.ensure_directories()
        _vector_store = VectorStore()
    return _vector_store
