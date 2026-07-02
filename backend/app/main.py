from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import chat, documents, exams, health
from app.config import get_settings
from app.security import public_error_message, validate_cors_origins
from app.schemas.common import ErrorResponse


def create_app() -> FastAPI:
    settings = get_settings()
    validate_cors_origins(settings.allowed_origin_list, allow_credentials=True)
    app = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        description=(
            "Closed-loop RAG API for EXAM AGENT. FastAPI exposes application "
            "contracts while ADK owns AI orchestration."
        ),
        openapi_version="3.1.0",
        servers=[
            {"url": "http://localhost:8000", "description": "Local development"},
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origin_list,
        allow_origin_regex=settings.allowed_origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(exams.router)

    @app.middleware("http")
    async def security_headers(_: Request, call_next):
        response = await call_next(_)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if not settings.is_local:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        payload = ErrorResponse(code=str(exc.status_code), message=public_error_message(exc, settings))
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump(mode="json", by_alias=True))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        payload = ErrorResponse(code="INTERNAL_SERVER_ERROR", message=public_error_message(exc, settings))
        return JSONResponse(status_code=500, content=payload.model_dump(mode="json", by_alias=True))

    return app


app = create_app()
