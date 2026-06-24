from fastapi import APIRouter, HTTPException, status

from app.agent.runner import get_agent_runtime
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ApiResponse


router = APIRouter(prefix="/api", tags=["Chat"])


@router.post(
    "/chat",
    response_model=ApiResponse[ChatResponse],
    summary="Ask EXAM AGENT a grounded document question",
)
async def chat(request: ChatRequest) -> ApiResponse[ChatResponse]:
    try:
        response = await get_agent_runtime().chat(request)
        return ApiResponse(data=response)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"ADK agent failure: {exc}") from exc

