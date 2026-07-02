import os
from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


LOCAL_CORS_ORIGIN_REGEX = r"^https?://(localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$"
LOCAL_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://[::1]:5173",
]


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_cloud_project: Optional[str] = None
    google_cloud_location: Optional[str] = None
    google_api_key: Optional[str] = None
    google_genai_use_vertexai: Optional[bool] = None
    gemini_model: str = "gemini-2.5-pro"
    gcs_bucket_name: Optional[str] = None
    rag_corpus_id: Optional[str] = None
    vector_index_id: Optional[str] = None
    allowed_origins: str = "http://localhost:5173"
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    environment: str = "local"
    local_data_dir: str = ".local_data"
    dev_mock_retriever: bool = True
    agent_mode: str = "auto"
    use_adk_runtime: bool = True
    allow_local_agent_fallback: bool = False
    max_upload_size_bytes: int = Field(default=25 * 1024 * 1024, ge=1)
    adk_app_name: str = "exam_agent"
    api_title: str = "EXAM AGENT API"
    api_version: str = "0.1.0"

    @property
    def allowed_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
        if self.is_local:
            for origin in LOCAL_DEV_ORIGINS:
                if origin not in origins:
                    origins.append(origin)
        return origins

    @property
    def allowed_origin_regex(self) -> Optional[str]:
        if self.is_local:
            return LOCAL_CORS_ORIGIN_REGEX
        return None

    @property
    def is_local(self) -> bool:
        return self.environment.lower() in {"local", "dev", "development", "test"}

    @property
    def has_managed_retrieval_config(self) -> bool:
        return bool(self.rag_corpus_id or self.vector_index_id)

    @property
    def has_google_model_config(self) -> bool:
        return bool(
            self.google_api_key
            or (
                self.google_genai_use_vertexai
                and self.google_cloud_project
                and self.google_cloud_location
            )
        )

    @property
    def active_agent_mode(self) -> str:
        if self.agent_mode == "offline":
            return "offline"
        if self.agent_mode == "online":
            return "online"
        if self.use_adk_runtime and self.has_google_model_config:
            return "online"
        return "offline"

    @field_validator("agent_mode")
    @classmethod
    def validate_agent_mode(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"auto", "online", "offline"}:
            raise ValueError("agent_mode must be one of: auto, online, offline")
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()


def configure_google_runtime_environment(settings: Settings) -> None:
    """Expose .env-backed Google settings to ADK and google-genai."""
    if settings.agent_mode == "offline":
        return

    values: dict[str, str | None] = {
        "GOOGLE_CLOUD_PROJECT": settings.google_cloud_project,
        "GOOGLE_CLOUD_LOCATION": settings.google_cloud_location,
        "GOOGLE_API_KEY": settings.google_api_key,
    }
    if settings.google_genai_use_vertexai is not None:
        values["GOOGLE_GENAI_USE_VERTEXAI"] = str(settings.google_genai_use_vertexai).lower()

    for key, value in values.items():
        if value:
            os.environ[key] = value
