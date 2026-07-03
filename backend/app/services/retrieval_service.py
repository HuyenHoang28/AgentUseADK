import math
import re
import unicodedata
from collections import Counter
from typing import Optional

from app.config import Settings
from app.schemas.document import DocumentChunk, RetrievedChunk
from app.services.metadata_service import MetadataService


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "been",
    "being",
    "by",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "from",
    "had",
    "has",
    "have",
    "how",
    "in",
    "into",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "please",
    "that",
    "the",
    "their",
    "there",
    "these",
    "this",
    "to",
    "was",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "ai",
    "ban",
    "bang",
    "biet",
    "cac",
    "cai",
    "cho",
    "co",
    "cua",
    "duoc",
    "gi",
    "hay",
    "hien",
    "hoac",
    "khong",
    "la",
    "mot",
    "nao",
    "nay",
    "neu",
    "nhu",
    "nhung",
    "ngoai",
    "noi",
    "tai",
    "the",
    "thi",
    "trong",
    "tu",
    "va",
    "ve",
    "voi",
}
GENERIC_QUERY_PHRASES = {
    ("he", "thong"),
    ("muc", "tieu"),
    ("phan", "mem"),
    ("tieu", "chinh"),
}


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
        query_phrases = self._query_phrases(query_text)
        if not query_tokens:
            return []

        scored: list[RetrievedChunk] = []
        for chunk in chunks:
            score = self._score(query_tokens, chunk.chunk_text)
            if score > 0 and self._is_relevant_match(query_tokens, query_phrases, chunk.chunk_text, score):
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
        return Counter(self._filtered_token_sequence(value))

    def _filtered_token_sequence(self, value: str) -> list[str]:
        tokens = []
        for raw_token in TOKEN_RE.findall(value):
            token = self._normalize_token(raw_token)
            if len(token) <= 1 or token in STOPWORDS:
                continue
            tokens.append(token)
        return tokens

    def _all_token_sequence(self, value: str) -> list[str]:
        return [
            token
            for token in (self._normalize_token(raw_token) for raw_token in TOKEN_RE.findall(value))
            if len(token) > 1
        ]

    def _normalize_token(self, value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value.lower())
        token = "".join(character for character in normalized if not unicodedata.combining(character))
        token = token.replace("đ", "d")
        if token.endswith("'s"):
            token = token[:-2]
        for suffix in ("ing", "edly", "ed", "es", "s"):
            if len(token) > len(suffix) + 3 and token.endswith(suffix):
                return token[: -len(suffix)]
        return token

    def _query_phrases(self, query_text: str) -> set[tuple[str, str]]:
        raw_tokens = self._all_token_sequence(query_text)
        phrases = set()
        for first, second in zip(raw_tokens, raw_tokens[1:]):
            if first in STOPWORDS or second in STOPWORDS:
                continue
            phrase = (first, second)
            if phrase in GENERIC_QUERY_PHRASES:
                continue
            phrases.add(phrase)
        return phrases

    def _text_phrases(self, text: str) -> set[tuple[str, str]]:
        tokens = self._all_token_sequence(text)
        return set(zip(tokens, tokens[1:]))

    def _is_relevant_match(
        self,
        query_tokens: Counter[str],
        query_phrases: set[tuple[str, str]],
        text: str,
        score: float,
    ) -> bool:
        query_terms = set(query_tokens)
        text_terms = set(self._tokens(text))
        overlap = query_terms.intersection(text_terms)
        if not overlap:
            return False

        coverage = len(overlap) / len(query_terms)
        if query_phrases:
            phrase_hit = bool(query_phrases.intersection(self._text_phrases(text)))
            if phrase_hit and len(overlap) >= min(2, len(query_terms)):
                return True
            if len(query_terms) <= 2 and coverage == 1.0:
                return True
            return False

        if len(query_terms) == 1:
            return score >= 0.08
        if len(query_terms) == 2:
            return coverage == 1.0

        required_overlap = max(2, math.ceil(len(query_terms) * 0.7))
        return len(overlap) >= required_overlap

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