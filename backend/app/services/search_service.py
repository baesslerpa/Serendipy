"""Search service with hybrid search and reranking."""

import logging
import time
from typing import Any

from app.config import settings
from app.core.bm25_index import get_bm25_index
from app.core.embedding import get_embedding_engine
from app.core.reranker import get_reranker
from app.core.vector_store import get_vector_store
from app.models.search import (
    SearchFilters,
    SearchRequest,
    SearchResponse,
    SearchResult,
    SimilarRequest,
    SimilarResponse,
)

logger = logging.getLogger(__name__)


class SearchService:
    """
    Service for searching documents using hybrid search.

    Combines:
    1. Semantic search (ChromaDB with embeddings)
    2. Keyword search (BM25)
    3. Reciprocal Rank Fusion (RRF) for merging results
    4. Optional cross-encoder reranking
    """

    def __init__(self):
        self.embedding_engine = get_embedding_engine()
        self.vector_store = get_vector_store()
        self.bm25_index = get_bm25_index()
        self._reranker = None  # Lazy load

    @property
    def reranker(self):
        """Lazy load reranker only when needed."""
        if self._reranker is None and settings.use_reranking:
            self._reranker = get_reranker()
        return self._reranker

    def search(self, request: SearchRequest) -> SearchResponse:
        """
        Execute search query.

        Args:
            request: Search request with query and options

        Returns:
            SearchResponse with ranked results
        """
        start_time = time.time()

        # Get more candidates for fusion/reranking
        retrieval_k = settings.retrieval_top_k

        if request.search_type == "semantic":
            results = self._semantic_search(
                request.query, retrieval_k, request.filters
            )
        elif request.search_type == "keyword":
            results = self._keyword_search(request.query, retrieval_k)
        else:  # hybrid
            results = self._hybrid_search(
                request.query, retrieval_k, request.filters
            )

        # Rerank if enabled and requested
        if request.rerank and self.reranker and results:
            results = self.reranker.rerank(
                request.query,
                results,
                top_k=request.top_k,
            )
        else:
            results = results[: request.top_k]

        # Add context if requested
        if request.include_context:
            results = self._add_context(results)

        # Convert to response format
        search_results = [
            SearchResult(
                chunk_id=r.get("chunk_id", ""),
                document_id=r.get("document_id", ""),
                file_name=r.get("file_name", ""),
                file_path=r.get("file_path", ""),
                content=r.get("content", r.get("text", "")),
                context_before=r.get("context_before", ""),
                context_after=r.get("context_after", ""),
                score=r.get("rerank_score", r.get("rrf_score", r.get("score", 0))),
                semantic_score=r.get("semantic_score"),
                bm25_score=r.get("bm25_score"),
                rerank_score=r.get("rerank_score"),
                page_number=r.get("page_number"),
                section_header=r.get("section_header", ""),
                highlights=self._extract_highlights(request.query, r.get("content", "")),
            )
            for r in results
        ]

        took_ms = int((time.time() - start_time) * 1000)

        return SearchResponse(
            query=request.query,
            total_results=len(search_results),
            took_ms=took_ms,
            results=search_results,
        )

    def find_similar(self, request: SimilarRequest) -> SimilarResponse:
        """
        Find documents similar to a given document or chunk.

        Args:
            request: Similar request with source document/chunk

        Returns:
            SimilarResponse with similar documents
        """
        # Get source embedding
        if request.chunk_id:
            source = self.vector_store.get(ids=[request.chunk_id])
            if not source["ids"]:
                raise ValueError(f"Chunk not found: {request.chunk_id}")
            source_text = source["documents"][0]
            source_chunk_id = request.chunk_id
        else:
            # Get first chunk of document
            source = self.vector_store.get(
                where={"document_id": request.document_id},
                limit=1,
            )
            if not source["ids"]:
                raise ValueError(f"Document not found: {request.document_id}")
            source_text = source["documents"][0]
            source_chunk_id = source["ids"][0]

        # Get embedding and search
        query_embedding = self.embedding_engine.embed_document(source_text)

        # Build filter
        where_filter = None
        if request.exclude_same_document:
            where_filter = {"document_id": {"$ne": request.document_id}}

        results = self.vector_store.search(
            query_embedding=query_embedding,
            n_results=request.top_k,
            where=where_filter,
        )

        # Format results
        similar_results = []
        for i, chunk_id in enumerate(results["ids"]):
            metadata = results["metadatas"][i] if results["metadatas"] else {}
            distance = results["distances"][i] if results["distances"] else 0
            score = 1 - distance  # Convert distance to similarity

            similar_results.append(
                SearchResult(
                    chunk_id=chunk_id,
                    document_id=metadata.get("document_id", ""),
                    file_name=metadata.get("file_name", ""),
                    file_path=metadata.get("file_path", ""),
                    content=results["documents"][i] if results["documents"] else "",
                    score=score,
                    semantic_score=score,
                    page_number=metadata.get("page_number"),
                    section_header=metadata.get("section_header", ""),
                )
            )

        # Get source document name
        source_meta = self.vector_store.get(ids=[source_chunk_id])
        source_doc_name = ""
        if source_meta["metadatas"]:
            source_doc_name = source_meta["metadatas"][0].get("file_name", "")

        return SimilarResponse(
            source_document=source_doc_name,
            source_chunk_id=source_chunk_id,
            similar_documents=similar_results,
        )

    def _semantic_search(
        self,
        query: str,
        n_results: int,
        filters: SearchFilters | None,
    ) -> list[dict[str, Any]]:
        """Execute semantic search via ChromaDB."""
        query_embedding = self.embedding_engine.embed_query(query)

        # Build ChromaDB filter
        where_filter = self._build_chroma_filter(filters)

        results = self.vector_store.search(
            query_embedding=query_embedding,
            n_results=n_results,
            where=where_filter,
        )

        # Format results
        formatted = []
        for i, chunk_id in enumerate(results["ids"]):
            metadata = results["metadatas"][i] if results["metadatas"] else {}
            distance = results["distances"][i] if results["distances"] else 0
            score = 1 - distance  # Convert distance to similarity

            formatted.append({
                "chunk_id": chunk_id,
                "content": results["documents"][i] if results["documents"] else "",
                "score": score,
                "semantic_score": score,
                **metadata,
            })

        return formatted

    def _keyword_search(
        self,
        query: str,
        n_results: int,
    ) -> list[dict[str, Any]]:
        """Execute BM25 keyword search."""
        bm25_results = self.bm25_index.search(query, n_results=n_results)

        if not bm25_results:
            return []

        # Get document details from vector store
        chunk_ids = [r[0] for r in bm25_results]
        scores = {r[0]: r[1] for r in bm25_results}

        docs = self.vector_store.get(ids=chunk_ids)

        formatted = []
        for i, chunk_id in enumerate(docs["ids"]):
            metadata = docs["metadatas"][i] if docs["metadatas"] else {}
            bm25_score = scores.get(chunk_id, 0)

            formatted.append({
                "chunk_id": chunk_id,
                "content": docs["documents"][i] if docs["documents"] else "",
                "score": bm25_score,
                "bm25_score": bm25_score,
                **metadata,
            })

        # Sort by BM25 score
        formatted.sort(key=lambda x: x["bm25_score"], reverse=True)
        return formatted

    def _hybrid_search(
        self,
        query: str,
        n_results: int,
        filters: SearchFilters | None,
    ) -> list[dict[str, Any]]:
        """
        Execute hybrid search combining semantic and BM25.

        Uses Reciprocal Rank Fusion (RRF) to merge results.
        """
        # Get results from both methods
        semantic_results = self._semantic_search(query, n_results, filters)
        bm25_results = self._keyword_search(query, n_results)

        # Apply RRF
        k = settings.rrf_k  # RRF constant (typically 60)
        rrf_scores: dict[str, float] = {}
        all_results: dict[str, dict[str, Any]] = {}

        # Process semantic results
        for rank, result in enumerate(semantic_results):
            chunk_id = result["chunk_id"]
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0) + 1 / (k + rank + 1)
            if chunk_id not in all_results:
                all_results[chunk_id] = result

        # Process BM25 results
        for rank, result in enumerate(bm25_results):
            chunk_id = result["chunk_id"]
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0) + 1 / (k + rank + 1)
            if chunk_id not in all_results:
                all_results[chunk_id] = result
            else:
                # Merge scores
                all_results[chunk_id]["bm25_score"] = result.get("bm25_score")

        # Sort by RRF score
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)

        # Build final results
        results = []
        for chunk_id in sorted_ids[:n_results]:
            result = all_results[chunk_id]
            result["rrf_score"] = rrf_scores[chunk_id]
            result["score"] = rrf_scores[chunk_id]
            results.append(result)

        return results

    def _build_chroma_filter(
        self,
        filters: SearchFilters | None,
    ) -> dict[str, Any] | None:
        """Build ChromaDB where filter from search filters."""
        if not filters:
            return None

        conditions = []

        if filters.file_types:
            conditions.append({"file_type": {"$in": filters.file_types}})

        if filters.language:
            conditions.append({"language": filters.language})

        # Note: ChromaDB doesn't support date comparisons directly,
        # so date filters would need to be handled differently
        # (e.g., storing dates as timestamps)

        if not conditions:
            return None

        if len(conditions) == 1:
            return conditions[0]

        return {"$and": conditions}

    def _add_context(
        self,
        results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Add surrounding context to search results."""
        for result in results:
            document_id = result.get("document_id")
            chunk_index = result.get("chunk_index")

            if document_id is None or chunk_index is None:
                continue

            # Get previous chunk
            prev_chunks = self.vector_store.get(
                where={
                    "$and": [
                        {"document_id": document_id},
                        {"chunk_index": chunk_index - 1},
                    ]
                },
                limit=1,
            )
            if prev_chunks["documents"]:
                result["context_before"] = prev_chunks["documents"][0][:500]

            # Get next chunk
            next_chunks = self.vector_store.get(
                where={
                    "$and": [
                        {"document_id": document_id},
                        {"chunk_index": chunk_index + 1},
                    ]
                },
                limit=1,
            )
            if next_chunks["documents"]:
                result["context_after"] = next_chunks["documents"][0][:500]

        return results

    def _extract_highlights(
        self,
        query: str,
        content: str,
        max_highlights: int = 5,
    ) -> list[str]:
        """Extract matching terms for highlighting."""
        query_terms = set(query.lower().split())
        highlights = []

        for term in query_terms:
            if term in content.lower():
                highlights.append(term)

            if len(highlights) >= max_highlights:
                break

        return highlights


# Singleton instance
_search_service: SearchService | None = None


def get_search_service() -> SearchService:
    """Get or create the singleton search service."""
    global _search_service
    if _search_service is None:
        _search_service = SearchService()
    return _search_service
