"""Cross-encoder reranker for improving search results."""

import logging
from typing import Any

from sentence_transformers import CrossEncoder

from app.config import settings

logger = logging.getLogger(__name__)


class Reranker:
    """
    Cross-encoder reranker for improving search result relevance.

    Uses a cross-encoder model to compute more accurate relevance
    scores between query and candidate documents. More expensive
    than bi-encoder but more accurate for top results.
    """

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.rerank_model

        logger.info(f"Loading reranker model: {self.model_name}")
        self.model = CrossEncoder(self.model_name)

    def rerank(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        top_k: int | None = None,
        score_key: str = "rerank_score",
    ) -> list[dict[str, Any]]:
        """
        Rerank candidates using cross-encoder.

        Args:
            query: Search query
            candidates: List of candidate dicts with 'content' or 'text' field
            top_k: Number of results to return (None = all)
            score_key: Key to use for storing rerank score

        Returns:
            Reranked list of candidates with added score
        """
        if not candidates:
            return []

        # Prepare query-document pairs
        pairs = []
        for candidate in candidates:
            text = candidate.get("content") or candidate.get("text", "")
            pairs.append((query, text))

        # Compute scores
        scores = self.model.predict(pairs)

        # Add scores to candidates
        for i, score in enumerate(scores):
            candidates[i][score_key] = float(score)

        # Sort by rerank score descending
        candidates.sort(key=lambda x: x.get(score_key, 0), reverse=True)

        if top_k:
            return candidates[:top_k]
        return candidates

    def score_pair(self, query: str, document: str) -> float:
        """
        Score a single query-document pair.

        Args:
            query: Search query
            document: Document text

        Returns:
            Relevance score
        """
        score = self.model.predict([(query, document)])
        return float(score[0])

    def get_model_info(self) -> dict[str, Any]:
        """Get information about the loaded model."""
        return {
            "model_name": self.model_name,
            "max_length": getattr(self.model, "max_length", None),
        }


# Singleton instance (lazy loaded because reranker is optional)
_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    """Get or create the singleton reranker."""
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker
