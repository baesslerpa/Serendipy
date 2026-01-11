"""Embedding engine using sentence-transformers with MPS acceleration."""

import logging
from typing import Literal

import torch
from sentence_transformers import SentenceTransformer

from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingEngine:
    """
    Embedding engine for generating document and query embeddings.

    Uses the E5 multilingual model which requires specific prefixes:
    - "query: " for search queries
    - "passage: " for document passages

    Optimized for Apple Silicon with MPS acceleration.
    """

    def __init__(
        self,
        model_name: str | None = None,
        device: Literal["auto", "mps", "cuda", "cpu"] | None = None,
        batch_size: int | None = None,
    ):
        self.model_name = model_name or settings.embedding_model
        self.batch_size = batch_size or settings.embedding_batch_size
        self.device = self._select_device(device or settings.embedding_device)

        logger.info(f"Loading embedding model {self.model_name} on {self.device}")
        self.model = SentenceTransformer(self.model_name, device=self.device)

        # Get embedding dimension
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        logger.info(f"Embedding dimension: {self.embedding_dim}")

    def _select_device(self, device: str) -> str:
        """Select the best available device."""
        if device == "auto":
            if torch.backends.mps.is_available():
                return "mps"
            elif torch.cuda.is_available():
                return "cuda"
            else:
                return "cpu"
        return device

    def embed_query(self, query: str) -> list[float]:
        """
        Generate embedding for a search query.

        Args:
            query: The search query text

        Returns:
            List of floats representing the embedding vector
        """
        # E5 models require "query: " prefix for queries
        prefixed_query = f"query: {query}"

        embedding = self.model.encode(
            prefixed_query,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embedding.tolist()

    def embed_document(self, text: str) -> list[float]:
        """
        Generate embedding for a single document/passage.

        Args:
            text: The document text

        Returns:
            List of floats representing the embedding vector
        """
        # E5 models require "passage: " prefix for documents
        prefixed_text = f"passage: {text}"

        embedding = self.model.encode(
            prefixed_text,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embedding.tolist()

    def embed_documents(
        self,
        texts: list[str],
        show_progress: bool = True,
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple documents in batches.

        Args:
            texts: List of document texts
            show_progress: Whether to show progress bar

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        # E5 models require "passage: " prefix for documents
        prefixed_texts = [f"passage: {text}" for text in texts]

        embeddings = self.model.encode(
            prefixed_texts,
            batch_size=self.batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embeddings.tolist()

    def compute_similarity(
        self,
        query_embedding: list[float],
        document_embeddings: list[list[float]],
    ) -> list[float]:
        """
        Compute cosine similarity between query and documents.

        Args:
            query_embedding: Query embedding vector
            document_embeddings: List of document embedding vectors

        Returns:
            List of similarity scores (0-1, higher is more similar)
        """
        import numpy as np

        query_vec = np.array(query_embedding)
        doc_vecs = np.array(document_embeddings)

        # Embeddings are already normalized, so dot product = cosine similarity
        similarities = np.dot(doc_vecs, query_vec)

        return similarities.tolist()

    def clear_cache(self) -> None:
        """Clear GPU/MPS cache to free memory."""
        if self.device == "mps" and torch.backends.mps.is_available():
            torch.mps.empty_cache()
        elif self.device == "cuda" and torch.cuda.is_available():
            torch.cuda.empty_cache()

    def get_model_info(self) -> dict:
        """Get information about the loaded model."""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "embedding_dim": self.embedding_dim,
            "batch_size": self.batch_size,
            "max_seq_length": self.model.max_seq_length,
        }


# Singleton instance for reuse
_embedding_engine: EmbeddingEngine | None = None


def get_embedding_engine() -> EmbeddingEngine:
    """Get or create the singleton embedding engine."""
    global _embedding_engine
    if _embedding_engine is None:
        _embedding_engine = EmbeddingEngine()
    return _embedding_engine
