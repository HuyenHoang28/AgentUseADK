from fastapi import APIRouter, HTTPException, status

from app.agent.runner import get_agent_runtime
from app.schemas.common import ApiResponse
from app.schemas.exam import ExamGenerationRequest, ExamResponse


router = APIRouter(prefix="/api/exams", tags=["Exams"])


@router.post(
    "/generate",
    response_model=ApiResponse[ExamResponse],
    summary="Generate a practice exam through EXAM AGENT",
)
async def generate_exam(request: ExamGenerationRequest) -> ApiResponse[ExamResponse]:
    try:
        response = await get_agent_runtime().generate_exam(request)
        return ApiResponse(data=response)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"ADK agent failure: {exc}") from exc

