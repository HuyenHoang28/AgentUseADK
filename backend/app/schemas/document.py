from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import Field

from app.schemas.common import CamelModel


class DocumentStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    DELETED = "deleted"


class PageText(CamelModel):
    page_number: int = Field(..., ge=1)
    text: str


class DocumentBase(CamelModel):
    file_name: str
    file_type: str
    total_pages: int = Field(default=0, ge=0)
    ingest_status: DocumentStatus = DocumentStatus.PROCESSING
    user_id: Optional[str] = None


class DocumentCreate(DocumentBase):
    document_id: str
    source_uri: str


class DocumentResponse(DocumentBase):
    document_id: str
    source_uri: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error_message: Optional[str] = None


class DocumentChunk(CamelModel):
    document_id: str
    file_name: str
    file_type: str
    page_number: int = Field(..., ge=1)
    chunk_id: str
    chunk_text: str
    source_uri: str
    user_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ingest_status: DocumentStatus = DocumentStatus.READY


class RetrievedChunk(DocumentChunk):
    score: float = Field(..., ge=0)


class StorageUploadResult(CamelModel):
    document_id: str
    file_name: str
    file_type: str
    source_uri: str
    local_path: str
    user_id: Optional[str] = None


class IngestionResult(CamelModel):
    document: DocumentResponse
    chunks_indexed: int

