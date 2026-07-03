import re
import string
import time
from functools import lru_cache
from typing import Optional

from app.agent.exam_agent import root_agent
from app.agent.prompts import REFUSAL_MESSAGE
from app.agent.tools import (
    generate_adaptive_quiz_from_sources,
    generate_exam_from_sources,
    generate_flashcards_from_sources,
)
from app.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import Citation
from app.schemas.document import RetrievedChunk
from app.schemas.exam import (
    AdaptiveQuizRequest,
    AdaptiveQuizResponse,
    ExamGenerationRequest,
    ExamResponse,
    FlashcardGenerationRequest,
    FlashcardSetResponse,
)
from app.services.factory import get_exam_service, get_metadata_service, get_retrieval_service


ONLINE_MODE_REQUIREMENT = "Online agent mode requires GOOGLE_API_KEY, or GOOGLE_GENAI_USE_VERTEXAI=true with GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION."

GREETING_RESPONSES = {
    "hello": "Hello! I'm EXAM AGENT. Upload your study materials and I can help you review, answer questions, or generate a practice exam.",
    "hi": "Hello! I'm EXAM AGENT. Upload your study materials and I can help you review, answer questions, or generate a practice exam.",
    "xin chào": "Xin chào! Bạn có thể tải tài liệu lên, sau đó mình sẽ giúp bạn hỏi đáp kiến thức hoặc tạo đề ôn tập dựa trên tài liệu đó.",
    "chào bạn": "Xin chào! Bạn có thể tải tài liệu lên, sau đó mình sẽ giúp bạn hỏi đáp kiến thức hoặc tạo đề ôn tập dựa trên tài liệu đó.",
    "thank you": "You're welcome. I can keep helping you review from your uploaded documents.",
    "thanks": "You're welcome. I can keep helping you review from your uploaded documents.",
    "cảm ơn": "Không có gì! Mình luôn sẵn sàng giúp bạn ôn tập từ tài liệu đã tải lên.",
    "bye": "Goodbye. Come back when you want to review more from your documents.",
    "ok": "Ok. Upload a document or ask a question when you're ready.",
}

DETAILED_QUESTION_MARKERS = (
    "chi tiết",
    "phân tích",
    "giải thích",
    "ví dụ",
    "so sánh",
    "vì sao",
    "tại sao",
    "how",
    "why",
    "explain",
    "analyze",
    "compare",
    "example",
)

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+|\n+")
ADK_QUOTA_RETRY_RE = re.compile(r"retry(?:\s+in|delay['\"]?:?\s*['\"]?)\s*(\d+(?:\.\d+)?)\s*s", re.IGNORECASE)
ADK_QUOTA_MARKERS = (
    "429",
    "resource_exhausted",
    "quota",
    "rate limit",
    "retrydelay",
    "retry in",
)


class AdkRuntimeUnavailable(RuntimeError):
    """Raised when the live ADK runtime cannot complete an agent request."""


class ExamAgentRuntime:
    """FastAPI-facing runner that routes work through the ADK agent when available."""

    def __init__(self):
        self.settings = get_settings()
        self._session_ids: set[tuple[str, str]] = set()
        self._adk_runner = None
        self._session_service = None
        self._adk_quota_blocked_until = 0.0

    async def chat(self, request: ChatRequest) -> ChatResponse:
        simple_response = self._simple_conversation(request.message)
        if simple_response:
            return ChatResponse(
                answer=simple_response,
                citations=[],
                session_id=request.session_id,
                routed_through_adk=False,
                used_retrieval=False,
            )

        if not get_metadata_service().list_documents(user_id=request.user_id):
            return ChatResponse(
                answer="Please upload documents first so I can answer from your supplied materials.",
                citations=[],
                session_id=request.session_id,
                routed_through_adk=False,
                used_retrieval=False,
            )

        chunks = await self._retrieve_grounding_chunks(request)
        if not chunks:
            return ChatResponse(
                answer=REFUSAL_MESSAGE,
                citations=[],
                session_id=request.session_id,
                routed_through_adk=False,
                used_retrieval=True,
            )

        citations = [self._citation(chunk) for chunk in chunks]
        source_chunks = [chunk.chunk_id for chunk in chunks]

        if self._should_use_live_adk():
            grounded_prompt = self._build_grounded_prompt(request, chunks)
            adk_answer = await self._run_adk(grounded_prompt, request.user_id, request.session_id)
            if adk_answer:
                return ChatResponse(
                    answer=adk_answer.strip(),
                    citations=citations,
                    source_chunks=source_chunks,
                    session_id=request.session_id,
                    routed_through_adk=True,
                    used_retrieval=True,
                )
            if not self._allows_local_agent_fallback():
                raise AdkRuntimeUnavailable("ADK completed without a final text response.")

        return ChatResponse(
            answer=self._compose_local_answer(request, chunks),
            citations=citations,
            source_chunks=source_chunks,
            session_id=request.session_id,
            routed_through_adk=False,
            used_retrieval=True,
        )

    async def generate_exam(self, request: ExamGenerationRequest) -> ExamResponse:
        prompt = (
            "Generate a practice exam from uploaded document sources only. "
            f"Topic: {request.topic or 'all available material'}. "
            f"MCQ: {request.num_mcq}. Essay: {request.num_essay}."
        )
        routed_through_adk = await self._try_route_live_adk(prompt, request.user_id, request.session_id)


        payload = await generate_exam_from_sources(
            document_ids=request.document_ids,
            topic=request.topic,
            num_mcq=request.num_mcq,
            num_essay=request.num_essay,
            user_id=request.user_id,
        )
        exam = ExamResponse.model_validate(payload)
        exam.routed_through_adk = routed_through_adk
        return exam

    async def generate_flashcards(self, request: FlashcardGenerationRequest) -> FlashcardSetResponse:
        prompt = (
            "Create flashcards from uploaded document sources only. "
            f"Topic: {request.topic or 'all available material'}. "
            f"Count: {request.count}."
        )
        routed_through_adk = await self._try_route_live_adk(prompt, request.user_id, request.session_id)
        payload = await generate_flashcards_from_sources(
            document_ids=request.document_ids,
            topic=request.topic,
            count=request.count,
            user_id=request.user_id,
        )
        flashcards = FlashcardSetResponse.model_validate(payload)
        flashcards.routed_through_adk = routed_through_adk
        return flashcards

    async def generate_adaptive_quiz(self, request: AdaptiveQuizRequest) -> AdaptiveQuizResponse:
        prompt = (
            "Create an adaptive quiz from uploaded document sources only. "
            f"Topic: {request.topic or 'all available material'}. "
            f"Count: {request.count}. "
            f"Prior missed source chunks: {len(request.incorrect_chunk_ids)}."
        )
        routed_through_adk = await self._try_route_live_adk(prompt, request.user_id, request.session_id)
        payload = await generate_adaptive_quiz_from_sources(
            document_ids=request.document_ids,
            topic=request.topic,
            count=request.count,
            incorrect_chunk_ids=request.incorrect_chunk_ids,
            user_id=request.user_id,
        )
        quiz = AdaptiveQuizResponse.model_validate(payload)
        quiz.routed_through_adk = routed_through_adk
        return quiz

    async def _try_route_live_adk(self, prompt: str, user_id: Optional[str], session_id: str) -> bool:
        if not self._should_use_live_adk() or self._is_adk_quota_blocked():
            return False

        try:
            adk_answer = await self._run_adk(prompt, user_id, session_id)
        except AdkRuntimeUnavailable as exc:
            if not self._is_adk_quota_error(exc):
                raise
            self._remember_adk_quota_delay(exc)
            return False

        if not adk_answer and not self._allows_local_agent_fallback() and not self._is_adk_quota_blocked():
            raise AdkRuntimeUnavailable("ADK completed without a final text response.")
        return bool(adk_answer)

    async def _run_adk(
        self,
        message: str,
        user_id: Optional[str],
        session_id: str,
    ) -> Optional[str]:
        if root_agent is None:
            if self._allows_local_agent_fallback():
                return None
            raise AdkRuntimeUnavailable(
                "ADK root_agent is not available. Install google-adk and check backend/app/agent/exam_agent.py."
            )

        try:
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            from google.genai import types
        except Exception as exc:
            if self._allows_local_agent_fallback():
                return None
            raise AdkRuntimeUnavailable(f"ADK runtime imports failed: {exc}") from exc

        try:
            if self._session_service is None:
                self._session_service = InMemorySessionService()
            if self._adk_runner is None:
                self._adk_runner = Runner(
                    agent=root_agent,
                    app_name=self.settings.adk_app_name,
                    session_service=self._session_service,
                )

            actual_user_id = user_id or "anonymous"
            session_key = (actual_user_id, session_id)
            if session_key not in self._session_ids:
                await self._session_service.create_session(
                    app_name=self.settings.adk_app_name,
                    user_id=actual_user_id,
                    session_id=session_id,
                )
                self._session_ids.add(session_key)

            content = types.Content(role="user", parts=[types.Part(text=message)])
            events = self._adk_runner.run_async(
                user_id=actual_user_id,
                session_id=session_id,
                new_message=content,
            )
            async for event in events:
                if event.is_final_response() and event.content and event.content.parts:
                    return event.content.parts[0].text
        except Exception as exc:
            if self._is_adk_quota_error(exc):
                self._remember_adk_quota_delay(exc)
            if self._allows_local_agent_fallback():
                return None
            raise AdkRuntimeUnavailable(f"ADK runtime failed: {exc}") from exc
        return None

    async def _local_grounded_chat(self, request: ChatRequest) -> ChatResponse:
        documents = get_metadata_service().list_documents(user_id=request.user_id)
        if not documents:
            return ChatResponse(
                answer="Please upload documents first so I can answer from your supplied materials.",
                citations=[],
                session_id=request.session_id,
                routed_through_adk=False,
                used_retrieval=False,
            )

        chunks = await self._retrieve_grounding_chunks(request)
        if not chunks:
            return ChatResponse(
                answer=REFUSAL_MESSAGE,
                citations=[],
                session_id=request.session_id,
                routed_through_adk=False,
                used_retrieval=True,
            )

        citations = [self._citation(chunk) for chunk in chunks]
        return ChatResponse(
            answer=self._compose_local_answer(request, chunks),
            citations=citations,
            source_chunks=[chunk.chunk_id for chunk in chunks],
            session_id=request.session_id,
            routed_through_adk=False,
            used_retrieval=True,
        )

    def _simple_conversation(self, message: str) -> Optional[str]:
        normalized = message.strip().lower().strip(string.punctuation + " ")
        return GREETING_RESPONSES.get(normalized)

    async def _retrieve_grounding_chunks(self, request: ChatRequest) -> list[RetrievedChunk]:
        return await get_retrieval_service().query(
            query_text=request.message,
            top_k=request.top_k,
            document_ids=request.document_ids or None,
            user_id=request.user_id,
        )

    def _build_grounded_prompt(self, request: ChatRequest, chunks: list[RetrievedChunk]) -> str:
        detail_mode = "detailed" if self._is_detailed_question(request.message) else "concise"
        context_lines = []
        for index, chunk in enumerate(chunks, start=1):
            context_lines.append(
                f"[{index}] {chunk.file_name}, trang {chunk.page_number}, chunk {chunk.chunk_id}\n"
                f"{self._excerpt(chunk, limit=900)}"
            )
        context = "\n\n".join(context_lines)
        return f"""
Bạn là EXAM AGENT trong chế độ trả lời dựa trên RAG đóng.

Câu hỏi của người dùng:
{request.message}

Chế độ trả lời: {detail_mode}

Ngữ cảnh được backend retrieval từ tài liệu người dùng:
{context}

Yêu cầu:
- Trả lời bằng tiếng Việt.
- Chỉ dùng thông tin trong phần ngữ cảnh ở trên.
- Không dùng web search, không dùng kiến thức ngoài tài liệu, không tự bịa thêm dữ kiện.
- Không tự tạo danh sách citation; backend sẽ gắn citation riêng.
- Nếu ngữ cảnh không đủ để trả lời, chỉ trả đúng: {REFUSAL_MESSAGE}
- Nếu chế độ là concise, trả lời ngắn gọn với các phần: "Trả lời ngắn", "Ý chính", "Nguồn".
- Nếu chế độ là detailed, thêm phần "Giải thích" trước "Ý chính".
""".strip()

    def _compose_local_answer(self, request: ChatRequest, chunks: list[RetrievedChunk]) -> str:
        sentences = self._source_sentences(chunks)
        if not sentences:
            return REFUSAL_MESSAGE

        detailed = self._is_detailed_question(request.message)
        answer_sentence = sentences[0]
        key_points = sentences[: 4 if detailed else 3]
        lines = [
            "Trả lời ngắn:",
            f"Dựa trên tài liệu, {answer_sentence}",
            "",
        ]

        if detailed:
            explanation = " ".join(sentences[: min(len(sentences), 5)])
            lines.extend(
                [
                    "Giải thích:",
                    explanation,
                    "",
                ]
            )

        lines.append("Ý chính:")
        for point in key_points:
            lines.append(f"- {point}")

        lines.extend(["", "Nguồn:"])
        for source in self._source_labels(chunks):
            lines.append(f"- {source}")
        return "\n".join(lines)

    def _is_detailed_question(self, message: str) -> bool:
        normalized = message.lower()
        return any(marker in normalized for marker in DETAILED_QUESTION_MARKERS)

    def _source_sentences(self, chunks: list[RetrievedChunk]) -> list[str]:
        sentences: list[str] = []
        seen: set[str] = set()
        for chunk in chunks:
            for sentence in SENTENCE_SPLIT_RE.split(self._excerpt(chunk, limit=900)):
                cleaned = self._clean_sentence(sentence)
                if not cleaned:
                    continue
                key = cleaned.lower()
                if key in seen:
                    continue
                seen.add(key)
                sentences.append(cleaned)
        return sentences

    def _source_labels(self, chunks: list[RetrievedChunk]) -> list[str]:
        labels: list[str] = []
        seen: set[tuple[str, int]] = set()
        for chunk in chunks:
            key = (chunk.file_name, chunk.page_number)
            if key in seen:
                continue
            seen.add(key)
            labels.append(f"{chunk.file_name}, trang {chunk.page_number}")
        return labels

    def _clean_sentence(self, value: str) -> str:
        text = " ".join(value.split())
        return text.strip(" -•")

    def _should_use_live_adk(self) -> bool:
        if not self.settings.use_adk_runtime:
            return False
        if self.settings.agent_mode == "offline":
            return False
        if not self.settings.has_google_model_config:
            if self.settings.agent_mode == "online":
                raise AdkRuntimeUnavailable(ONLINE_MODE_REQUIREMENT)
            return False
        if root_agent is None:
            if self.settings.agent_mode == "online":
                raise AdkRuntimeUnavailable(
                    "Online agent mode requires a loaded ADK root_agent. Install google-adk and check backend/app/agent/exam_agent.py."
                )
            return False
        return True

    def _allows_local_agent_fallback(self) -> bool:
        return self.settings.agent_mode == "auto" or self.settings.allow_local_agent_fallback

    def _is_adk_quota_blocked(self) -> bool:
        return self._adk_quota_blocked_until > time.monotonic()

    def _is_adk_quota_error(self, exc: BaseException) -> bool:
        message = str(exc).lower()
        return any(marker in message for marker in ADK_QUOTA_MARKERS)

    def _remember_adk_quota_delay(self, exc: BaseException) -> None:
        message = str(exc)
        match = ADK_QUOTA_RETRY_RE.search(message)
        retry_seconds = float(match.group(1)) if match else 60.0
        retry_seconds = max(5.0, min(retry_seconds, 120.0))
        self._adk_quota_blocked_until = max(
            self._adk_quota_blocked_until,
            time.monotonic() + retry_seconds,
        )

    def _citation(self, chunk: RetrievedChunk) -> Citation:
        return Citation(
            document_id=chunk.document_id,
            file_name=chunk.file_name,
            page_number=chunk.page_number,
            chunk_id=chunk.chunk_id,
            source_uri=chunk.source_uri,
            excerpt=self._excerpt(chunk),
            score=chunk.score,
        )

    def _excerpt(self, chunk: RetrievedChunk, limit: int = 420) -> str:
        text = " ".join(chunk.chunk_text.split())
        if len(text) <= limit:
            return text
        return f"{text[: limit - 3].rstrip()}..."


@lru_cache
def get_agent_runtime() -> ExamAgentRuntime:
    return ExamAgentRuntime()
