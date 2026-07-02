from typing import Optional

from app.schemas.document import RetrievedChunk
from app.schemas.exam import ExamGenerationRequest
from app.services.factory import get_exam_service, get_metadata_service, get_retrieval_service


async def query_knowledge_base(
    query: str,
    top_k: int = 5,
    document_ids: Optional[list[str]] = None,
    user_id: Optional[str] = None,
) -> dict:
    """
    Retrieve relevant chunks from the user's uploaded documents only.

    Args:
        query: Academic or document-related user question.
        top_k: Maximum number of source chunks to return.
        document_ids: Optional document scope. When omitted, all user documents are eligible.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        A status and a list of chunks with citation metadata. Never returns web content.
    """
    chunks = await get_retrieval_service().query(
        query_text=query,
        top_k=top_k,
        document_ids=document_ids,
        user_id=user_id,
    )
    return {
        "status": "success" if chunks else "empty",
        "chunks": [chunk.model_dump(mode="json", by_alias=True) for chunk in chunks],
    }


async def generate_exam_from_sources(
    document_ids: Optional[list[str]] = None,
    topic: Optional[str] = None,
    num_mcq: int = 5,
    num_essay: int = 5,
    user_id: Optional[str] = None,
) -> dict:
    """
    Build a structured practice exam using retrieved uploaded-document chunks only.

    Args:
        document_ids: Optional documents to use for the exam.
        topic: Optional topic to focus retrieval.
        num_mcq: Number of multiple-choice questions to generate.
        num_essay: Number of essay questions to generate.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        Exam sections with citations, or an insufficient-material message.
    """
    request = ExamGenerationRequest(
        document_ids=document_ids or [],
        topic=topic,
        num_mcq=num_mcq,
        num_essay=num_essay,
        user_id=user_id,
    )
    needed = num_mcq + num_essay
    retrieval = get_retrieval_service()
    if topic:
        chunks = await retrieval.query(topic, top_k=max(needed, 5), document_ids=document_ids, user_id=user_id)
    else:
        source_chunks = await retrieval.get_sources(document_id=None, chunk_ids=None, user_id=user_id)
        if document_ids:
            allowed = set(document_ids)
            source_chunks = [chunk for chunk in source_chunks if chunk.document_id in allowed]
        chunks = [RetrievedChunk(**chunk.model_dump(), score=1.0) for chunk in source_chunks[:needed]]

    exam = get_exam_service().build_exam_from_chunks(request, chunks)
    return exam.model_dump(mode="json", by_alias=True)


async def list_documents(user_id: Optional[str] = None) -> dict:
    """
    List uploaded documents available to the current user.

    Args:
        user_id: Optional user scope used to keep document listings isolated.

    Returns:
        Documents with file name, type, page count, creation time, and ingest status.
    """
    documents = get_metadata_service().list_documents(user_id=user_id)
    return {
        "status": "success",
        "documents": [document.model_dump(mode="json", by_alias=True) for document in documents],
    }


async def get_document_sources(
    document_id: Optional[str] = None,
    chunk_ids: Optional[list[str]] = None,
    user_id: Optional[str] = None,
) -> dict:
    """
    Return source chunks for citation display.

    Args:
        document_id: Optional document to inspect.
        chunk_ids: Optional exact chunks to fetch.
        user_id: Optional user scope used to keep source access isolated.

    Returns:
        Source chunks with file name, page number, chunk text, and URI.
    """
    chunks = await get_retrieval_service().get_sources(
        document_id=document_id,
        chunk_ids=chunk_ids,
        user_id=user_id,
    )
    return {
        "status": "success",
        "sources": [chunk.model_dump(mode="json", by_alias=True) for chunk in chunks],
    }


async def delete_document(document_id: str, user_id: Optional[str] = None) -> dict:
    """
    Soft-delete a document and remove its indexed chunks.

    Args:
        document_id: Uploaded document identifier to delete.
        user_id: Optional user scope used to keep deletion isolated.

    Returns:
        Deletion status for metadata and retrieval index entries.
    """
    metadata_deleted = get_metadata_service().soft_delete_document(document_id, user_id=user_id)
    index_deleted = await get_retrieval_service().delete_document_index(document_id, user_id=user_id)
    return {
        "status": "success" if metadata_deleted and index_deleted else "not_found",
        "document_id": document_id,
    }


ADK_TOOLS = [
    query_knowledge_base,
    generate_exam_from_sources,
    list_documents,
    get_document_sources,
    delete_document,
]
