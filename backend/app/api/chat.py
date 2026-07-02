from fastapi import APIRouter, Depends, HTTPException, status

from app.agent.runner import AdkRuntimeUnavailable, get_agent_runtime
from app.security import get_request_user_id, resolve_body_user_id
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ApiResponse


router = APIRouter(prefix="/api", tags=["Chat"])


@router.post(
    "/chat",
    response_model=ApiResponse[ChatResponse],
    summary="Ask EXAM AGENT a grounded document question",
)
async def chat(
    request: ChatRequest,
    user_id: str = Depends(get_request_user_id),
) -> ApiResponse[ChatResponse]:
    try:
        scoped_user_id = resolve_body_user_id(user_id, request.user_id)
        scoped_request = request.model_copy(update={"user_id": scoped_user_id})
        response = await get_agent_runtime().chat(scoped_request)
        return ApiResponse(data=response)
    except AdkRuntimeUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="ADK agent failure") from exc
