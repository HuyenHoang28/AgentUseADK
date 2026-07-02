from fastapi import APIRouter, Depends, HTTPException, status

from app.agent.runner import AdkRuntimeUnavailable, get_agent_runtime
from app.security import get_request_user_id, resolve_body_user_id
from app.schemas.common import ApiResponse
from app.schemas.exam import ExamGenerationRequest, ExamResponse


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
