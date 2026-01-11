"""Document management API endpoints."""

from fastapi import APIRouter, HTTPException

from app.core.vector_store import get_vector_store
from app.models.document import ChunkInfo, DocumentInfo
from app.services.index_service import get_index_service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentInfo])
async def list_documents(
    limit: int = 100,
    offset: int = 0,
) -> list[DocumentInfo]:
    """
    List all indexed documents.

    Returns document metadata without full chunk content.
    """
    service = get_index_service()
    stats = service.get_stats()

    # Get unique documents from vector store
    vector_store = get_vector_store()
    results = vector_store.get(limit=10000)  # Get all to find unique docs

    # Group by document_id
    documents: dict[str, dict] = {}

    for i, chunk_id in enumerate(results["ids"]):
        metadata = results["metadatas"][i] if results["metadatas"] else {}
        doc_id = metadata.get("document_id", "")

        if doc_id and doc_id not in documents:
            documents[doc_id] = {
                "document_id": doc_id,
                "file_name": metadata.get("file_name", ""),
                "file_path": metadata.get("file_path", ""),
                "file_type": metadata.get("file_type", ""),
                "page_count": metadata.get("page_number", 1),
                "chunk_count": 0,
                "title": metadata.get("title", ""),
                "author": metadata.get("author", ""),
                "language": metadata.get("language"),
                "indexed_at": metadata.get("indexed_at"),
            }

        if doc_id:
            documents[doc_id]["chunk_count"] += 1
            # Update page count if higher
            page_num = metadata.get("page_number")
            if page_num and page_num > documents[doc_id]["page_count"]:
                documents[doc_id]["page_count"] = page_num

    # Convert to list and apply pagination
    doc_list = list(documents.values())
    doc_list = doc_list[offset : offset + limit]

    return [DocumentInfo(**doc) for doc in doc_list]


@router.get("/{document_id}", response_model=DocumentInfo)
async def get_document(
    document_id: str,
    include_chunks: bool = False,
) -> dict:
    """
    Get document details by ID.

    Optionally includes all chunks for the document.
    """
    vector_store = get_vector_store()

    # Get all chunks for this document
    results = vector_store.get(
        where={"document_id": document_id},
    )

    if not results["ids"]:
        raise HTTPException(status_code=404, detail="Document not found")

    # Build document info from first chunk metadata
    first_meta = results["metadatas"][0] if results["metadatas"] else {}

    doc_info = {
        "document_id": document_id,
        "file_name": first_meta.get("file_name", ""),
        "file_path": first_meta.get("file_path", ""),
        "file_type": first_meta.get("file_type", ""),
        "page_count": max(
            (m.get("page_number", 1) for m in results["metadatas"] if m),
            default=1,
        ),
        "chunk_count": len(results["ids"]),
        "title": first_meta.get("title", ""),
        "author": first_meta.get("author", ""),
        "language": first_meta.get("language"),
        "indexed_at": first_meta.get("indexed_at"),
    }

    if include_chunks:
        chunks = []
        for i, chunk_id in enumerate(results["ids"]):
            metadata = results["metadatas"][i] if results["metadatas"] else {}
            chunks.append(
                ChunkInfo(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    file_name=metadata.get("file_name", ""),
                    file_path=metadata.get("file_path", ""),
                    content=results["documents"][i] if results["documents"] else "",
                    page_number=metadata.get("page_number"),
                    section_header=metadata.get("section_header", ""),
                    chunk_index=metadata.get("chunk_index", 0),
                    total_chunks=metadata.get("total_chunks", len(results["ids"])),
                )
            )

        # Sort by chunk index
        chunks.sort(key=lambda x: x.chunk_index)
        doc_info["chunks"] = chunks

    return doc_info


@router.delete("/{document_id}")
async def delete_document(document_id: str) -> dict:
    """
    Delete a document and all its chunks.

    This removes the document from both the vector store and BM25 index.
    """
    service = get_index_service()

    if service.remove_document(document_id):
        return {"deleted": True, "document_id": document_id}

    raise HTTPException(status_code=404, detail="Document not found")


@router.get("/{document_id}/chunks", response_model=list[ChunkInfo])
async def get_document_chunks(
    document_id: str,
    page: int | None = None,
) -> list[ChunkInfo]:
    """
    Get all chunks for a document.

    Optionally filter by page number.
    """
    vector_store = get_vector_store()

    # Build filter
    where = {"document_id": document_id}
    if page is not None:
        where = {"$and": [{"document_id": document_id}, {"page_number": page}]}

    results = vector_store.get(where=where)

    if not results["ids"]:
        raise HTTPException(status_code=404, detail="Document or page not found")

    chunks = []
    for i, chunk_id in enumerate(results["ids"]):
        metadata = results["metadatas"][i] if results["metadatas"] else {}
        chunks.append(
            ChunkInfo(
                chunk_id=chunk_id,
                document_id=document_id,
                file_name=metadata.get("file_name", ""),
                file_path=metadata.get("file_path", ""),
                content=results["documents"][i] if results["documents"] else "",
                page_number=metadata.get("page_number"),
                section_header=metadata.get("section_header", ""),
                chunk_index=metadata.get("chunk_index", 0),
                total_chunks=metadata.get("total_chunks", 0),
            )
        )

    # Sort by chunk index
    chunks.sort(key=lambda x: x.chunk_index)
    return chunks
