import re
from datetime import datetime, timezone
from pathlib import Path

from app.schemas.document import (
    DocumentChunk,
    DocumentResponse,
    DocumentStatus,
    IngestionResult,
    PageText,
    StorageUploadResult,
)
from app.services.metadata_service import MetadataService
from app.services.retrieval_service import RetrievalService


class IngestionService:
    """Extracts text and sends chunks to the retrieval boundary."""

    def __init__(self, metadata_service: MetadataService, retrieval_service: RetrievalService):
        self.metadata_service = metadata_service
        self.retrieval_service = retrieval_service

    async def ingest_document(self, upload: StorageUploadResult) -> IngestionResult:
        document = DocumentResponse(
            document_id=upload.document_id,
            file_name=upload.file_name,
            file_type=upload.file_type,
            total_pages=0,
            ingest_status=DocumentStatus.PROCESSING,
            source_uri=upload.source_uri,
            user_id=upload.user_id,
        )
        self.metadata_service.save_document(document)

        try:
            pages = self.extract_text_by_page(Path(upload.local_path), upload.file_type)
            chunks = self.chunk_pages(upload, pages)
            await self.retrieval_service.index_chunks(chunks)
            document.total_pages = len(pages)
            document.ingest_status = DocumentStatus.READY
            document.updated_at = datetime.now(timezone.utc)
            self.metadata_service.save_document(document)
            return IngestionResult(document=document, chunks_indexed=len(chunks))
        except Exception as exc:
            self.metadata_service.mark_document_failed(upload.document_id, str(exc), user_id=upload.user_id)
            raise

    def extract_text_by_page(self, file_path: Path, file_type: str) -> list[PageText]:
        if file_type == "txt":
            text = file_path.read_text(encoding="utf-8-sig", errors="ignore").lstrip("\ufeff")
            pages = [part.strip() for part in text.split("\f") if part.strip()]
            return [PageText(page_number=index + 1, text=page) for index, page in enumerate(pages or [text])]

        if file_type == "pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(file_path))
            pages = []
            for index, page in enumerate(reader.pages):
                pages.append(PageText(page_number=index + 1, text=(page.extract_text() or "").strip()))
            return [page for page in pages if page.text]

        if file_type == "docx":
            from docx import Document

            doc = Document(str(file_path))
            text = "\n".join(paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip())
            return [PageText(page_number=1, text=text.strip())] if text.strip() else []

        if file_type == "pptx":
            from pptx import Presentation

            deck = Presentation(str(file_path))
            pages = []
            for index, slide in enumerate(deck.slides):
                parts = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        parts.append(shape.text.strip())
                if parts:
                    pages.append(PageText(page_number=index + 1, text="\n".join(parts)))
            return pages

        raise ValueError(f"Unsupported file type: {file_type}")

    def chunk_pages(self, upload: StorageUploadResult, pages: list[PageText]) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        for page in pages:
            for index, text in enumerate(self._split_text(page.text)):
                chunks.append(
                    DocumentChunk(
                        document_id=upload.document_id,
                        file_name=upload.file_name,
                        file_type=upload.file_type,
                        page_number=page.page_number,
                        chunk_id=f"{upload.document_id}:p{page.page_number}:c{index + 1}",
                        chunk_text=text,
                        source_uri=upload.source_uri,
                        user_id=upload.user_id,
                    )
                )
        if not chunks:
            raise ValueError("No extractable text was found in the uploaded document")
        return chunks

    def _split_text(self, text: str, max_chars: int = 1400, overlap: int = 180) -> list[str]:
        paragraphs = [part.strip() for part in re.split(r"\n{2,}", text) if part.strip()]
        chunks: list[str] = []
        current = ""
        for paragraph in paragraphs or [text.strip()]:
            if len(current) + len(paragraph) + 2 <= max_chars:
                current = f"{current}\n\n{paragraph}".strip()
                continue
            if current:
                chunks.append(current)
            current = paragraph[-max_chars:]
        if current:
            chunks.append(current)

        with_overlap = []
        previous_tail = ""
        for chunk in chunks:
            merged = f"{previous_tail}\n{chunk}".strip() if previous_tail else chunk
            with_overlap.append(merged[: max_chars + overlap])
            previous_tail = chunk[-overlap:]
        return with_overlap
