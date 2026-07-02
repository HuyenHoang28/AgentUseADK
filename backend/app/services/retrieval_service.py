import math
import re
from collections import Counter
from typing import Optional

from app.config import Settings
from app.schemas.document import DocumentChunk, RetrievedChunk
from app.services.metadata_service import MetadataService


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)


class RetrievalService:
    """Retrieval boundary backed by uploaded local knowledge-base chunks.

    The local backend is used for offline operation and for online ADK calls
    that need to ground Gemini in files stored on this laptop. A managed Google
    retrieval connector can still be added behind this same service contract.
    """

    def __init__(self, settings: Settings, metadata_service: MetadataService):
        self.settings = settings
        self.metadata_service = metadata_service

    async def index_chunks(self, chunks: list[DocumentChunk]) -> dict:
        self.metadata_service.save_chunks(chunks)
        return {
            "status": "success",
            "chunks_indexed": len(chunks),
            "retrieval_backend": self.backend_name,
        }

    async def query(
        self,
        query_text: str,
        top_k: int = 5,
        document_ids: Optional[list[str]] = None,
        user_id: Optional[str] = None,
    ) -> list[RetrievedChunk]:
        if self.settings.has_managed_retrieval_config and not self.settings.dev_mock_retriever:
            raise NotImplementedError(
                "Managed Google retrieval is configured but the concrete connector "
                "must be completed for this Google Cloud project."
            )

        chunks = self.metadata_service.list_chunks(document_ids=document_ids, user_id=user_id)
        if not chunks:
            return []

        query_tokens = self._tokens(query_text)
        scored: list[RetrievedChunk] = []
        for chunk in chunks:
            score = self._score(query_tokens, chunk.chunk_text)
            if score > 0:
                scored.append(RetrievedChunk(**chunk.model_dump(), score=score))

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    async def get_sources(
        self,
        document_id: Optional[str] = None,
        chunk_ids: Optional[list[str]] = None,
        user_id: Optional[str] = None,
    ) -> list[DocumentChunk]:
        document_ids = [document_id] if document_id else None
        return self.metadata_service.list_chunks(
            document_ids=document_ids,
            user_id=user_id,
            chunk_ids=chunk_ids,
        )

    async def delete_document_index(self, document_id: str, user_id: Optional[str] = None) -> bool:
        self.metadata_service.delete_chunks_for_document(document_id, user_id=user_id)
        return True

    @property
    def backend_name(self) -> str:
        if self.settings.has_managed_retrieval_config and not self.settings.dev_mock_retriever:
            return "google-managed-retrieval"
        return "local-knowledge-base"

    def _tokens(self, value: str) -> Counter[str]:
        return Counter(token.lower() for token in TOKEN_RE.findall(value) if len(token) > 1)

    def _score(self, query_tokens: Counter[str], text: str) -> float:
        text_tokens = self._tokens(text)
        if not query_tokens or not text_tokens:
            return 0.0

        overlap = set(query_tokens).intersection(text_tokens)
        if not overlap:
            return 0.0

        weighted = sum(query_tokens[token] * text_tokens[token] for token in overlap)
        norm = math.sqrt(sum(query_tokens.values())) * math.sqrt(sum(text_tokens.values()))
        return round(weighted / max(norm, 1.0), 4)
