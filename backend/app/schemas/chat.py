from typing import Optional

from pydantic import Field

from app.schemas.common import CamelModel, Citation


class ChatRequest(CamelModel):
    message: str = Field(..., min_length=1, max_length=8000)
    session_id: str = Field(default="default")
    user_id: Optional[str] = None
    document_ids: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=20)


class ChatResponse(CamelModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    source_chunks: list[str] = Field(default_factory=list)
    session_id: str = "default"
    routed_through_adk: bool = True
    used_retrieval: bool = False

