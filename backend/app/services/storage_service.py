from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import UploadFile

from app.config import Settings
from app.schemas.document import StorageUploadResult


SUPPORTED_FILE_TYPES = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".pptx": "pptx",
    ".txt": "txt",
}


class StorageService:
    """Stores original files in GCS when configured, otherwise local disk."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.local_upload_dir = Path(settings.local_data_dir) / "uploads"
        self.local_upload_dir.mkdir(parents=True, exist_ok=True)

    async def upload_file(self, file: UploadFile, user_id: Optional[str] = None) -> StorageUploadResult:
        file_name = Path(file.filename or "document").name
        suffix = Path(file_name).suffix.lower()
        if suffix not in SUPPORTED_FILE_TYPES:
            supported = ", ".join(sorted(SUPPORTED_FILE_TYPES))
            raise ValueError(f"Unsupported file type '{suffix}'. Supported types: {supported}")

        document_id = str(uuid4())
        file_type = SUPPORTED_FILE_TYPES[suffix]
        local_path = self.local_upload_dir / f"{document_id}_{file_name}"
        contents = await file.read()
        if not contents:
            raise ValueError("Uploaded file is empty")
        local_path.write_bytes(contents)

        source_uri = await self._upload_to_gcs(local_path, document_id, file_name, user_id)
        return StorageUploadResult(
            document_id=document_id,
            file_name=file_name,
            file_type=file_type,
            source_uri=source_uri,
            local_path=str(local_path),
            user_id=user_id,
        )

    async def delete_file(self, source_uri: str) -> bool:
        if source_uri.startswith("gs://"):
            return self._delete_from_gcs(source_uri)
        local_path = Path(source_uri.replace("file://", ""))
        if local_path.exists():
            local_path.unlink()
        return True

    async def _upload_to_gcs(
        self,
        local_path: Path,
        document_id: str,
        file_name: str,
        user_id: Optional[str],
    ) -> str:
        if not self.settings.gcs_bucket_name:
            return f"file://{local_path.resolve()}"

        try:
            from google.cloud import storage
        except ImportError as exc:
            raise RuntimeError("google-cloud-storage is required for GCS uploads") from exc

        client = storage.Client(project=self.settings.google_cloud_project)
        bucket = client.bucket(self.settings.gcs_bucket_name)
        prefix = user_id or "anonymous"
        blob_name = f"exam-agent/{prefix}/{document_id}/{file_name}"
        blob = bucket.blob(blob_name)
        blob.upload_from_filename(str(local_path))
        return f"gs://{self.settings.gcs_bucket_name}/{blob_name}"

    def _delete_from_gcs(self, source_uri: str) -> bool:
        if not self.settings.gcs_bucket_name:
            return False
        try:
            from google.cloud import storage
        except ImportError as exc:
            raise RuntimeError("google-cloud-storage is required for GCS deletes") from exc

        bucket_name, blob_name = source_uri.replace("gs://", "").split("/", 1)
        client = storage.Client(project=self.settings.google_cloud_project)
        client.bucket(bucket_name).blob(blob_name).delete()
        return True

