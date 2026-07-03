from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.agent.runner import AdkRuntimeUnavailable, get_agent_runtime
from app.security import get_request_user_id, resolve_body_user_id
from app.schemas.common import ApiResponse
from app.schemas.exam import (
    AdaptiveQuizRequest,
    AdaptiveQuizResponse,
    ExamExportRequest,
    ExamGenerationRequest,
    ExamResponse,
    FlashcardGenerationRequest,
    FlashcardSetResponse,
)
from app.services.factory import get_exam_service


router = APIRouter(prefix="/api/exams", tags=["Exams"])


@router.post(
    "/generate",
    response_model=ApiResponse[ExamResponse],
    summary="Generate a practice exam through EXAM AGENT",
)
async def generate_exam(
    request: ExamGenerationRequest,
    user_id: str = Depends(get_request_user_id),
) -> ApiResponse[ExamResponse]:
    try:
        scoped_user_id = resolve_body_user_id(user_id, request.user_id)
        scoped_request = request.model_copy(update={"user_id": scoped_user_id})
        response = await get_agent_runtime().generate_exam(scoped_request)
        return ApiResponse(data=response)
    except AdkRuntimeUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="ADK agent failure") from exc


@router.post(
    "/flashcards",
    response_model=ApiResponse[FlashcardSetResponse],
    summary="Generate citation-backed flashcards from uploaded documents",
)
async def generate_flashcards(
    request: FlashcardGenerationRequest,
    user_id: str = Depends(get_request_user_id),
) -> ApiResponse[FlashcardSetResponse]:
    try:
        scoped_user_id = resolve_body_user_id(user_id, request.user_id)
        scoped_request = request.model_copy(update={"user_id": scoped_user_id})
        response = await get_agent_runtime().generate_flashcards(scoped_request)
        return ApiResponse(data=response)
    except AdkRuntimeUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="ADK agent failure") from exc


@router.post(
    "/adaptive",
    response_model=ApiResponse[AdaptiveQuizResponse],
    summary="Generate an adaptive quiz from uploaded documents and prior mistakes",
)
async def generate_adaptive_quiz(
    request: AdaptiveQuizRequest,
    user_id: str = Depends(get_request_user_id),
) -> ApiResponse[AdaptiveQuizResponse]:
    try:
        scoped_user_id = resolve_body_user_id(user_id, request.user_id)
        scoped_request = request.model_copy(update={"user_id": scoped_user_id})
        response = await get_agent_runtime().generate_adaptive_quiz(scoped_request)
        return ApiResponse(data=response)
    except AdkRuntimeUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="ADK agent failure") from exc


@router.post(
    "/export",
    summary="Export a generated exam as Markdown, DOCX, or printable HTML",
)
async def export_exam(request: ExamExportRequest) -> Response:
    try:
        content, media_type, file_name = get_exam_service().export_exam(request)
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Exam export failed") from exc