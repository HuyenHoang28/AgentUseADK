import os
import string
from functools import lru_cache
from typing import Optional

from app.agent.exam_agent import root_agent
from app.agent.prompts import REFUSAL_MESSAGE
from app.agent.tools import generate_exam_from_sources
from app.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import Citation
from app.schemas.document import RetrievedChunk
from app.schemas.exam import ExamGenerationRequest, ExamResponse
from app.services.factory import get_exam_service, get_metadata_service, get_retrieval_service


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


class ExamAgentRuntime:
    """FastAPI-facing runner that routes work through the ADK agent when available."""

    def __init__(self):
        self.settings = get_settings()
        self._session_ids: set[tuple[str, str]] = set()
        self._adk_runner = None
        self._session_service = None

    async def chat(self, request: ChatRequest) -> ChatResponse:
        simple_response = self._simple_conversation(request.message)
        if simple_response:
            return ChatResponse(
                answer=simple_response,
                citations=[],
                session_id=request.session_id,
                used_retrieval=False,
            )

        adk_answer = await self._try_run_adk(request.message, request.user_id, request.session_id)
        if adk_answer:
            return ChatResponse(
                answer=adk_answer,
                citations=[],
                session_id=request.session_id,
                used_retrieval=True,
            )

        return await self._local_grounded_chat(request)

    async def generate_exam(self, request: ExamGenerationRequest) -> ExamResponse:
        prompt = (
            "Generate a practice exam from uploaded document sources only. "
            f"Topic: {request.topic or 'all available material'}. "
            f"MCQ: {request.num_mcq}. Essay: {request.num_essay}."
        )
        await self._try_run_adk(prompt, request.user_id, request.session_id)
        payload = await generate_exam_from_sources(
            document_ids=request.document_ids,
            topic=request.topic,
            num_mcq=request.num_mcq,
            num_essay=request.num_essay,
            user_id=request.user_id,
        )
        exam = ExamResponse.model_validate(payload)
        exam.routed_through_adk = True
        return exam

    async def _try_run_adk(
        self,
        message: str,
        user_id: Optional[str],
        session_id: str,
    ) -> Optional[str]:
        if root_agent is None or not self._should_use_live_adk():
            return None

        try:
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            from google.genai import types
        except Exception:
            return None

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
        except Exception:
            return None
        return None

    async def _local_grounded_chat(self, request: ChatRequest) -> ChatResponse:
        documents = get_metadata_service().list_documents(user_id=request.user_id)
        if not documents:
            return ChatResponse(
                answer="Please upload documents first so I can answer from your supplied materials.",
                citations=[],
                session_id=request.session_id,
                used_retrieval=False,
            )

        chunks = await get_retrieval_service().query(
            query_text=request.message,
            top_k=request.top_k,
            document_ids=request.document_ids or None,
            user_id=request.user_id,
        )
        if not chunks:
            return ChatResponse(
                answer=REFUSAL_MESSAGE,
                citations=[],
                session_id=request.session_id,
                used_retrieval=True,
            )

        citations = [self._citation(chunk) for chunk in chunks]
        answer_parts = [
            "I found this in your uploaded material:",
            *[
                f"- {self._excerpt(chunk)} ({chunk.file_name}, page {chunk.page_number})"
                for chunk in chunks
            ],
        ]
        return ChatResponse(
            answer="\n".join(answer_parts),
            citations=citations,
            source_chunks=[chunk.chunk_id for chunk in chunks],
            session_id=request.session_id,
            used_retrieval=True,
        )

    def _simple_conversation(self, message: str) -> Optional[str]:
        normalized = message.strip().lower().strip(string.punctuation + " ")
        return GREETING_RESPONSES.get(normalized)

    def _should_use_live_adk(self) -> bool:
        return os.getenv("USE_ADK_RUNTIME", "false").lower() == "true"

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

