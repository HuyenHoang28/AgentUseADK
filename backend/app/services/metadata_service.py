import json
from pathlib import Path
from threading import Lock
from typing import Optional

from app.config import Settings
from app.schemas.document import DocumentChunk, DocumentResponse, DocumentStatus


class MetadataService:
    """Small local metadata store for development and tests.

    Production deployments should replace this with a managed database while
    keeping the same service contract.
    """

    def __init__(self, settings: Settings):
        self.base_dir = Path(settings.local_data_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.documents_path = self.base_dir / "documents.json"
        self.chunks_path = self.base_dir / "chunks.json"
        self._lock = Lock()

    def list_documents(self, user_id: Optional[str] = None) -> list[DocumentResponse]:
        documents = [
            DocumentResponse.model_validate(item)
            for item in self._read_json(self.documents_path, [])
        ]
        visible = [doc for doc in documents if doc.ingest_status != DocumentStatus.DELETED]
        if user_id is not None:
            visible = [doc for doc in visible if doc.user_id == user_id]
        else:
            visible = [doc for doc in visible if doc.user_id is None]
        return sorted(visible, key=lambda doc: doc.created_at, reverse=True)

    def get_document(self, document_id: str, user_id: Optional[str] = None) -> Optional[DocumentResponse]:
        for document in self.list_documents(user_id=user_id):
            if document.document_id == document_id:
                return document
        return None

    def save_document(self, document: DocumentResponse) -> DocumentResponse:
        with self._lock:
            documents = self._read_json(self.documents_path, [])
            documents = [item for item in documents if item["documentId"] != document.document_id]
            documents.append(document.model_dump(mode="json", by_alias=True))
            self._write_json(self.documents_path, documents)
        return document

    def mark_document_failed(self, document_id: str, error_message: str, user_id: Optional[str] = None) -> None:
        document = self.get_document(document_id, user_id=user_id)
        if not document:
            return
        document.ingest_status = DocumentStatus.FAILED
        document.error_message = error_message
        self.save_document(document)

    def soft_delete_document(self, document_id: str, user_id: Optional[str] = None) -> bool:
        document = self.get_document(document_id, user_id=user_id)
        if not document:
            return False
        document.ingest_status = DocumentStatus.DELETED
        self.save_document(document)
        return True

    def save_chunks(self, chunks: list[DocumentChunk]) -> None:
        with self._lock:
            existing = self._read_json(self.chunks_path, [])
            chunk_ids = {chunk.chunk_id for chunk in chunks}
            existing = [item for item in existing if item["chunkId"] not in chunk_ids]
            existing.extend(chunk.model_dump(mode="json", by_alias=True) for chunk in chunks)
            self._write_json(self.chunks_path, existing)

    def list_chunks(
        self,
        document_ids: Optional[list[str]] = None,
        user_id: Optional[str] = None,
        chunk_ids: Optional[list[str]] = None,
    ) -> list[DocumentChunk]:
        chunks = [
            DocumentChunk.model_validate(item)
            for item in self._read_json(self.chunks_path, [])
        ]
        if document_ids:
            wanted_documents = set(document_ids)
            chunks = [chunk for chunk in chunks if chunk.document_id in wanted_documents]
        if user_id is not None:
            chunks = [chunk for chunk in chunks if chunk.user_id == user_id]
        else:
            chunks = [chunk for chunk in chunks if chunk.user_id is None]
        if chunk_ids:
            wanted_chunks = set(chunk_ids)
            chunks = [chunk for chunk in chunks if chunk.chunk_id in wanted_chunks]
        return chunks

    def delete_chunks_for_document(self, document_id: str, user_id: Optional[str] = None) -> int:
        with self._lock:
            existing = self._read_json(self.chunks_path, [])
            remaining = [
                item
                for item in existing
                if not (
                    item["documentId"] == document_id
                    and (user_id is None or item.get("userId") == user_id)
                )
            ]
            removed = len(existing) - len(remaining)
            self._write_json(self.chunks_path, remaining)
        return removed

    def _read_json(self, path: Path, default: list[dict]) -> list[dict]:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

    def _write_json(self, path: Path, data: list[dict]) -> None:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
