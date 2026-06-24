from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_cloud_project: Optional[str] = None
    google_cloud_location: Optional[str] = None
    gemini_model: str = "gemini-2.5-pro"
    gcs_bucket_name: Optional[str] = None
    rag_corpus_id: Optional[str] = None
    vector_index_id: Optional[str] = None
    allowed_origins: str = "http://localhost:5173"
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    environment: str = "local"
    local_data_dir: str = ".local_data"
    dev_mock_retriever: bool = True
    adk_app_name: str = "exam_agent"
    api_title: str = "EXAM AGENT API"
    api_version: str = "0.1.0"

    @property
    def allowed_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def is_local(self) -> bool:
        return self.environment.lower() in {"local", "dev", "development", "test"}

    @property
    def has_managed_retrieval_config(self) -> bool:
        return bool(self.rag_corpus_id or self.vector_index_id)


@lru_cache
def get_settings() -> Settings:
    return Settings()

