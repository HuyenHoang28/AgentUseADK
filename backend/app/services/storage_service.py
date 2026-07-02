from io import BytesIO
from pathlib import Path
import re
from typing import Optional
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import UploadFile

from app.config import Settings
from app.schemas.document import StorageUploadResult


SUPPORTED_FILE_TYPES = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".pptx": "pptx",
    ".txt": "txt",
}

ALLOWED_CONTENT_TYPES = {
    ".pdf": {"application/pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
    ".pptx": {
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/octet-stream",
    },
    ".txt": {"text/plain", "application/octet-stream"},
}

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


class StorageService:
    """Stores original files in GCS when configured, otherwise local disk."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.local_upload_dir = Path(settings.local_data_dir) / "uploads"
        self.local_upload_dir.mkdir(parents=True, exist_ok=True)

    async def upload_file(self, file: UploadFile, user_id: Optional[str] = None) -> StorageUploadResult:
        file_name = self._sanitize_filename(Path(file.filename or "document").name)
        suffix = Path(file_name).suffix.lower()
        if suffix not in SUPPORTED_FILE_TYPES:
            supported = ", ".join(sorted(SUPPORTED_FILE_TYPES))
            raise ValueError(f"Unsupported file type '{suffix}'. Supported types: {supported}")
        self._validate_content_type(suffix, file.content_type)

        document_id = str(uuid4())
        file_type = SUPPORTED_FILE_TYPES[suffix]
        local_path = self.local_upload_dir / f"{document_id}_{file_name}"
        contents = await self._read_upload_bytes(file)
        if not contents:
            raise ValueError("Uploaded file is empty")
        self._validate_file_signature(suffix, contents)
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
        resolved_path = local_path.resolve()
        upload_root = self.local_upload_dir.resolve()
        if upload_root not in resolved_path.parents and resolved_path != upload_root:
            raise ValueError("Refusing to delete file outside the upload directory")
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
        if bucket_name != self.settings.gcs_bucket_name:
            raise ValueError("Refusing to delete object outside the configured GCS bucket")
        client = storage.Client(project=self.settings.google_cloud_project)
        client.bucket(bucket_name).blob(blob_name).delete()
        return True

    async def _read_upload_bytes(self, file: UploadFile) -> bytes:
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > self.settings.max_upload_size_bytes:
                raise ValueError(
                    f"File too large. Maximum size is {self.settings.max_upload_size_bytes} bytes"
                )
            chunks.append(chunk)
        return b"".join(chunks)

    def _sanitize_filename(self, file_name: str) -> str:
        sanitized = SAFE_FILENAME_RE.sub("_", file_name).strip(" .")
        if not sanitized or not Path(sanitized).suffix:
            raise ValueError("Uploaded file name must include a supported extension")
        return sanitized[:180]

    def _validate_content_type(self, suffix: str, content_type: Optional[str]) -> None:
        if not content_type:
            return
        media_type = content_type.split(";", 1)[0].strip().lower()
        if media_type not in ALLOWED_CONTENT_TYPES[suffix]:
            raise ValueError(f"Unsupported media type '{media_type}' for {suffix}")

    def _validate_file_signature(self, suffix: str, contents: bytes) -> None:
        if suffix == ".pdf" and not contents.startswith(b"%PDF"):
            raise ValueError("File content does not match .pdf")
        if suffix == ".txt":
            if b"\x00" in contents[:4096]:
                raise ValueError("File content does not match .txt")
            return
        if suffix in {".docx", ".pptx"}:
            expected_member = "word/document.xml" if suffix == ".docx" else "ppt/presentation.xml"
            try:
                with ZipFile(BytesIO(contents)) as archive:
                    if expected_member not in archive.namelist():
                        raise ValueError(f"File content does not match {suffix}")
            except BadZipFile as exc:
                raise ValueError(f"File content does not match {suffix}") from exc
