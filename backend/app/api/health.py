from fastapi import APIRouter

from app.agent.exam_agent import root_agent
from app.config import get_settings
from app.schemas.common import ApiResponse, CamelModel
from app.services.factory import get_retrieval_service


router = APIRouter(prefix="/api", tags=["Health"])


class HealthPayload(CamelModel):
    status: str
    environment: str
    gemini_model: str
    agent_mode: str
    active_agent_mode: str
    google_model_configured: bool
    retrieval_backend: str
    managed_retrieval_configured: bool
    adk_runtime_enabled: bool
    adk_agent_loaded: bool
    local_agent_fallback_enabled: bool
    local_knowledge_base_path: str


@router.get("/health", response_model=ApiResponse[HealthPayload], summary="Backend health check")
async def health_check() -> ApiResponse[HealthPayload]:
    settings = get_settings()
    return ApiResponse(
        data=HealthPayload(
            status="ok",
            environment=settings.environment,
            gemini_model=settings.gemini_model,
            agent_mode=settings.agent_mode,
            active_agent_mode=settings.active_agent_mode,
            google_model_configured=settings.has_google_model_config,
            retrieval_backend=get_retrieval_service().backend_name,
            managed_retrieval_configured=settings.has_managed_retrieval_config,
            adk_runtime_enabled=settings.use_adk_runtime,
            adk_agent_loaded=root_agent is not None,
            local_agent_fallback_enabled=settings.allow_local_agent_fallback,
            local_knowledge_base_path=settings.local_data_dir,
        )
    )
