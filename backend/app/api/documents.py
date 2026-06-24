from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Path, UploadFile, status

from app.agent.tools import delete_document
from app.schemas.common import ApiResponse, CamelModel
from app.schemas.document import DocumentResponse, IngestionResult
from app.services.factory import get_ingestion_service, get_metadata_service, get_storage_service


router = APIRouter(prefix="/api/documents", tags=["Documents"])


class DocumentListPayload(CamelModel):
    documents: list[DocumentResponse]


@router.post(
    "/upload",
    response_model=ApiResponse[IngestionResult],
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest a study document",
)
async def upload_document(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(default=None),
) -> ApiResponse[IngestionResult]:
    try:
        upload = await get_storage_service().upload_file(file, user_id=user_id)
        result = await get_ingestion_service().ingest_document(upload)
        return ApiResponse(data=result, message="document uploaded")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("", response_model=ApiResponse[DocumentListPayload], summary="List uploaded documents")
async def list_documents(user_id: Optional[str] = None) -> ApiResponse[DocumentListPayload]:
    documents = get_metadata_service().list_documents(user_id=user_id)
    return ApiResponse(data=DocumentListPayload(documents=documents))


@router.delete(
    "/{document_id}",
    response_model=ApiResponse[dict],
    summary="Soft-delete a document and its indexed chunks",
)
async def remove_document(
    document_id: str = Path(..., min_length=1),
) -> ApiResponse[dict]:
    result = await delete_document(document_id)
    if result["status"] == "not_found":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return ApiResponse(data=result, message="document deleted")

