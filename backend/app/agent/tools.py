from typing import Optional

from pydantic import ValidationError

from app.schemas.document import RetrievedChunk
from app.schemas.exam import AdaptiveQuizRequest, ExamGenerationRequest, FlashcardGenerationRequest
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
        document_ids: Optional documents to use as the retrieval scope. When omitted, all user documents are eligible.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        A status and a list of chunks with citation metadata. Never returns web content or ungrounded knowledge.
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
        document_ids: Optional documents to use for the exam. When omitted, all ready documents for the user are eligible.
        topic: Optional topic to focus retrieval. Use a concise course concept or chapter name.
        num_mcq: Number of multiple-choice questions to generate, from 1 to 20.
        num_essay: Number of essay questions to generate, from 1 to 20.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        Exam sections with citations and answer key, or an insufficient-material message when grounded content is not enough.
    """
    try:
        request = ExamGenerationRequest(
            document_ids=document_ids or [],
            topic=topic,
            num_mcq=num_mcq,
            num_essay=num_essay,
            user_id=user_id,
        )
    except ValidationError as exc:
        return _validation_error(exc)

    needed = request.num_mcq + request.num_essay
    chunks = await _select_chunks(
        document_ids=request.document_ids,
        topic=request.topic,
        count=max(needed * 3, needed),
        user_id=request.user_id,
    )
    exam = get_exam_service().build_exam_from_chunks(request, chunks)
    return exam.model_dump(mode="json", by_alias=True)


async def generate_flashcards_from_sources(
    document_ids: Optional[list[str]] = None,
    topic: Optional[str] = None,
    count: int = 8,
    user_id: Optional[str] = None,
) -> dict:
    """
    Create citation-backed flashcards from the user's uploaded documents.

    Args:
        document_ids: Optional document IDs that limit which uploaded files can be used. Leave empty to use all user documents.
        topic: Optional topic or chapter to focus card generation. If omitted, cards are built from the first available source chunks.
        count: Number of flashcards to create, from 1 to 50. Use a smaller number for quick review sessions.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        A flashcard set where each card has a front prompt, a back answer, and citations pointing to the source chunk.
    """
    try:
        request = FlashcardGenerationRequest(
            document_ids=document_ids or [],
            topic=topic,
            count=count,
            user_id=user_id,
        )
    except ValidationError as exc:
        return _validation_error(exc)

    chunks = await _select_chunks(
        document_ids=request.document_ids,
        topic=request.topic,
        count=max(request.count * 3, request.count),
        user_id=request.user_id,
    )
    flashcards = get_exam_service().build_flashcards_from_chunks(request, chunks)
    return flashcards.model_dump(mode="json", by_alias=True)


async def generate_adaptive_quiz_from_sources(
    document_ids: Optional[list[str]] = None,
    topic: Optional[str] = None,
    count: int = 5,
    incorrect_chunk_ids: Optional[list[str]] = None,
    user_id: Optional[str] = None,
) -> dict:
    """
    Create an adaptive multiple-choice quiz from uploaded documents and prior mistakes.

    Args:
        document_ids: Optional document IDs that limit which uploaded files can be used. Leave empty to use all user documents.
        topic: Optional topic or chapter for general quiz retrieval when there are not enough weak-source chunks.
        count: Number of adaptive quiz questions to create, from 1 to 20.
        incorrect_chunk_ids: Source chunk IDs missed by the learner in the previous round. These are prioritized first.
        user_id: Optional user scope used to keep retrieval isolated.

    Returns:
        Multiple-choice quiz questions with correct options and citations. Weak chunks are prioritized when provided.
    """
    try:
        request = AdaptiveQuizRequest(
            document_ids=document_ids or [],
            topic=topic,
            count=count,
            incorrect_chunk_ids=incorrect_chunk_ids or [],
            user_id=user_id,
        )
    except ValidationError as exc:
        return _validation_error(exc)

    chunks, focus = await _select_adaptive_chunks(request)
    quiz = get_exam_service().build_adaptive_quiz_from_chunks(request, chunks, focus=focus)
    return quiz.model_dump(mode="json", by_alias=True)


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


async def _select_chunks(
    document_ids: list[str],
    topic: Optional[str],
    count: int,
    user_id: Optional[str],
) -> list[RetrievedChunk]:
    retrieval = get_retrieval_service()
    if topic:
        chunks = await retrieval.query(topic, top_k=max(count, 5), document_ids=document_ids or None, user_id=user_id)
        if chunks:
            return chunks[:count]

    source_chunks = await retrieval.get_sources(document_id=None, chunk_ids=None, user_id=user_id)
    if document_ids:
        allowed = set(document_ids)
        source_chunks = [chunk for chunk in source_chunks if chunk.document_id in allowed]
    candidate_limit = max(count, 20)
    return [RetrievedChunk(**chunk.model_dump(), score=1.0) for chunk in source_chunks[:candidate_limit]]


async def _select_adaptive_chunks(request: AdaptiveQuizRequest) -> tuple[list[RetrievedChunk], str]:
    retrieval = get_retrieval_service()
    selected: list[RetrievedChunk] = []
    seen: set[str] = set()
    allowed_document_ids = set(request.document_ids)

    if request.incorrect_chunk_ids:
        weak_sources = await retrieval.get_sources(chunk_ids=request.incorrect_chunk_ids, user_id=request.user_id)
        if allowed_document_ids:
            weak_sources = [chunk for chunk in weak_sources if chunk.document_id in allowed_document_ids]
        for chunk in weak_sources:
            if chunk.chunk_id not in seen:
                selected.append(RetrievedChunk(**chunk.model_dump(), score=1.0))
                seen.add(chunk.chunk_id)

    if len(selected) < request.count:
        filler = await _select_chunks(
            document_ids=request.document_ids,
            topic=request.topic,
            count=max(request.count * 3, 8),
            user_id=request.user_id,
        )
        for chunk in filler:
            if chunk.chunk_id in seen:
                continue
            selected.append(chunk)
            seen.add(chunk.chunk_id)
            if len(selected) >= request.count:
                break

    focus = "weak_sources" if request.incorrect_chunk_ids and selected else "general_review"
    return selected[: request.count], focus


def _validation_error(exc: ValidationError) -> dict:
    return {
        "status": "error",
        "error": True,
        "errorType": "validation_error",
        "message": "Invalid tool input. Check numeric ranges and field formats before retrying.",
        "details": exc.errors(),
    }


ADK_TOOLS = [
    query_knowledge_base,
    generate_exam_from_sources,
    generate_flashcards_from_sources,
    generate_adaptive_quiz_from_sources,
    list_documents,
    get_document_sources,
    delete_document,
]