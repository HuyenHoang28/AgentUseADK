from fastapi import APIRouter

from app.config import get_settings
from app.schemas.common import ApiResponse, CamelModel
from app.services.factory import get_retrieval_service


router = APIRouter(prefix="/api", tags=["Health"])


class HealthPayload(CamelModel):
    status: str
    environment: str
    gemini_model: str
    retrieval_backend: str
    managed_retrieval_configured: bool


@router.get("/health", response_model=ApiResponse[HealthPayload], summary="Backend health check")
async def health_check() -> ApiResponse[HealthPayload]:
    settings = get_settings()
    return ApiResponse(
        data=HealthPayload(
            status="ok",
            environment=settings.environment,
            gemini_model=settings.gemini_model,
            retrieval_backend=get_retrieval_service().backend_name,
            managed_retrieval_configured=settings.has_managed_retrieval_config,
        )
    )

