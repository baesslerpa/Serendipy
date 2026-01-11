"""BM25 keyword search index."""

import logging
import pickle
import re
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

from app.config import settings

logger = logging.getLogger(__name__)


class BM25Index:
    """
    BM25 keyword search index for hybrid search.

    Provides fast keyword-based retrieval that complements
    semantic search, especially for exact term matching.
    """

    def __init__(self, index_path: str | None = None):
        self.index_path = Path(index_path or settings.bm25_index_path)

        self.bm25: BM25Okapi | None = None
        self.chunk_ids: list[str] = []
        self.corpus: list[list[str]] = []

        # Try to load existing index
        if self.index_path.exists():
            self.load()

    def _tokenize(self, text: str) -> list[str]:
        """
        Tokenize text for BM25 indexing.

        Simple tokenization that:
        - Lowercases text
        - Splits on whitespace and punctuation
        - Keeps alphanumeric tokens
        """
        # Convert to lowercase
        text = text.lower()

        # Split on non-alphanumeric characters
        tokens = re.findall(r"\b\w+\b", text)

        # Filter very short tokens
        tokens = [t for t in tokens if len(t) > 1]

        return tokens

    def build(self, chunk_ids: list[str], texts: list[str]) -> None:
        """
        Build BM25 index from documents.

        Args:
            chunk_ids: Unique identifiers for each chunk
            texts: Document texts to index
        """
        if not chunk_ids:
            logger.warning("No documents to index")
            return

        logger.info(f"Building BM25 index for {len(chunk_ids)} documents")

        self.chunk_ids = chunk_ids
        self.corpus = [self._tokenize(text) for text in texts]
        self.bm25 = BM25Okapi(self.corpus)

        self.save()
        logger.info("BM25 index built and saved")

    def add(self, chunk_ids: list[str], texts: list[str]) -> None:
        """
        Add documents to existing index.

        Note: BM25Okapi doesn't support incremental updates,
        so we rebuild the entire index.

        Args:
            chunk_ids: Unique identifiers for new chunks
            texts: Document texts to add
        """
        if not chunk_ids:
            return

        # Add new documents
        self.chunk_ids.extend(chunk_ids)
        self.corpus.extend([self._tokenize(text) for text in texts])

        # Rebuild index
        self.bm25 = BM25Okapi(self.corpus)
        self.save()

        logger.debug(f"Added {len(chunk_ids)} documents to BM25 index")

    def remove(self, chunk_ids_to_remove: set[str]) -> None:
        """
        Remove documents from index.

        Note: Requires full rebuild.

        Args:
            chunk_ids_to_remove: Set of chunk IDs to remove
        """
        if not chunk_ids_to_remove or not self.chunk_ids:
            return

        # Filter out removed documents
        new_chunk_ids = []
        new_corpus = []

        for i, chunk_id in enumerate(self.chunk_ids):
            if chunk_id not in chunk_ids_to_remove:
                new_chunk_ids.append(chunk_id)
                new_corpus.append(self.corpus[i])

        self.chunk_ids = new_chunk_ids
        self.corpus = new_corpus

        # Rebuild index
        if self.corpus:
            self.bm25 = BM25Okapi(self.corpus)
        else:
            self.bm25 = None

        self.save()
        logger.debug(f"Removed {len(chunk_ids_to_remove)} documents from BM25 index")

    def search(
        self,
        query: str,
        n_results: int = 50,
    ) -> list[tuple[str, float]]:
        """
        Search for documents matching the query.

        Args:
            query: Search query text
            n_results: Number of results to return

        Returns:
            List of (chunk_id, score) tuples, sorted by score descending
        """
        if self.bm25 is None or not self.chunk_ids:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)

        # Get top N indices
        scored_indices = [(i, scores[i]) for i in range(len(scores))]
        scored_indices.sort(key=lambda x: x[1], reverse=True)
        top_indices = scored_indices[:n_results]

        # Return (chunk_id, score) pairs
        results = [(self.chunk_ids[i], score) for i, score in top_indices if score > 0]

        return results

    def save(self) -> None:
        """Save index to disk."""
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "chunk_ids": self.chunk_ids,
            "corpus": self.corpus,
        }

        with open(self.index_path, "wb") as f:
            pickle.dump(data, f)

        logger.debug(f"BM25 index saved to {self.index_path}")

    def load(self) -> bool:
        """
        Load index from disk.

        Returns:
            True if loaded successfully, False otherwise
        """
        if not self.index_path.exists():
            return False

        try:
            with open(self.index_path, "rb") as f:
                data = pickle.load(f)

            self.chunk_ids = data["chunk_ids"]
            self.corpus = data["corpus"]

            if self.corpus:
                self.bm25 = BM25Okapi(self.corpus)

            logger.info(f"BM25 index loaded: {len(self.chunk_ids)} documents")
            return True

        except Exception as e:
            logger.error(f"Failed to load BM25 index: {e}")
            return False

    def reset(self) -> None:
        """Clear the index."""
        self.bm25 = None
        self.chunk_ids = []
        self.corpus = []

        if self.index_path.exists():
            self.index_path.unlink()

        logger.warning("BM25 index has been reset")

    def count(self) -> int:
        """Get number of documents in index."""
        return len(self.chunk_ids)

    def get_stats(self) -> dict[str, Any]:
        """Get index statistics."""
        return {
            "document_count": len(self.chunk_ids),
            "index_path": str(self.index_path),
            "index_exists": self.index_path.exists(),
            "avg_doc_length": (
                sum(len(doc) for doc in self.corpus) / len(self.corpus)
                if self.corpus
                else 0
            ),
        }


# Singleton instance for reuse
_bm25_index: BM25Index | None = None


def get_bm25_index() -> BM25Index:
    """Get or create the singleton BM25 index."""
    global _bm25_index
    if _bm25_index is None:
        settings.ensure_directories()
        _bm25_index = BM25Index()
    return _bm25_index
