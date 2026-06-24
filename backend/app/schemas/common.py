from datetime import datetime, timezone
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    words = value.split("_")
    return words[0] + "".join(word.capitalize() for word in words[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        use_enum_values=True,
        arbitrary_types_allowed=True,
    )


T = TypeVar("T")


class ApiResponse(CamelModel, Generic[T]):
    data: T
    message: str = "ok"


class ErrorDetail(CamelModel):
    field: Optional[str] = None
    message: str


class ErrorResponse(CamelModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Citation(CamelModel):
    document_id: str
    file_name: str
    page_number: int
    chunk_id: str
    source_uri: Optional[str] = None
    excerpt: str
    score: Optional[float] = None

