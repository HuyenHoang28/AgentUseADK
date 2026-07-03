from enum import Enum
from typing import Optional

from pydantic import Field

from app.schemas.common import CamelModel, Citation


class QuestionExplanation(CamelModel):
    correct: str
    incorrect: dict[str, str] = Field(default_factory=dict)
    key_takeaway: str


class DifficultyMixin(CamelModel):
    difficulty: str = "easy"
    learning_objective: str = "concept_understanding"


class ExamGenerationRequest(CamelModel):
    document_ids: list[str] = Field(default_factory=list)
    topic: Optional[str] = Field(default=None, max_length=300)
    num_mcq: int = Field(default=5, ge=1, le=20)
    num_essay: int = Field(default=5, ge=1, le=20)
    session_id: str = "default"
    user_id: Optional[str] = None


class MultipleChoiceQuestion(DifficultyMixin):
    question_id: str
    question: str
    options: dict[str, str]
    correct_option: str = Field(pattern="^[A-D]$")
    explanation: Optional[QuestionExplanation] = None
    citations: list[Citation]


class EssayQuestion(DifficultyMixin):
    question_id: str
    question: str
    outline: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    sample_answer: Optional[str] = None
    citations: list[Citation]


class DetailedAnswer(CamelModel):
    question_id: str
    answer: str
    explanation: Optional[QuestionExplanation] = None
    outline: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    sample_answer: Optional[str] = None
    citations: list[Citation]


class ExamResponse(CamelModel):
    title: str = "EXAM AGENT Practice Exam"
    section_a: list[MultipleChoiceQuestion] = Field(default_factory=list)
    section_b: list[EssayQuestion] = Field(default_factory=list)
    section_c: list[DetailedAnswer] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    insufficient_material: bool = False
    message: Optional[str] = None
    markdown: str = ""
    routed_through_adk: bool = True


class FlashcardGenerationRequest(CamelModel):
    document_ids: list[str] = Field(default_factory=list)
    topic: Optional[str] = Field(default=None, max_length=300)
    count: int = Field(default=8, ge=1, le=50)
    session_id: str = "default"
    user_id: Optional[str] = None


class Flashcard(DifficultyMixin):
    card_id: str
    front: str
    back: str
    key_points: list[str] = Field(default_factory=list)
    memory_hint: Optional[str] = None
    citations: list[Citation]


class FlashcardSetResponse(CamelModel):
    title: str = "EXAM AGENT Flashcards"
    flashcards: list[Flashcard] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    insufficient_material: bool = False
    message: Optional[str] = None
    routed_through_adk: bool = True


class AdaptiveQuizAttempt(CamelModel):
    question_id: str
    chunk_id: str
    selected_option: Optional[str] = Field(default=None, pattern="^[A-D]$")
    correct: bool = False


class AdaptiveQuizRequest(CamelModel):
    document_ids: list[str] = Field(default_factory=list)
    topic: Optional[str] = Field(default=None, max_length=300)
    count: int = Field(default=5, ge=1, le=20)
    incorrect_chunk_ids: list[str] = Field(default_factory=list)
    previous_attempts: list[AdaptiveQuizAttempt] = Field(default_factory=list)
    session_id: str = "default"
    user_id: Optional[str] = None


class AdaptiveQuizQuestion(DifficultyMixin):
    question_id: str
    prompt: str
    options: dict[str, str]
    correct_option: str = Field(pattern="^[A-D]$")
    explanation: Optional[QuestionExplanation] = None
    citations: list[Citation]
    focus_reason: str = "general_review"
    source_weakness: Optional[str] = None
    review_tip: Optional[str] = None


class AdaptiveQuizResponse(CamelModel):
    title: str = "EXAM AGENT Adaptive Quiz"
    questions: list[AdaptiveQuizQuestion] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    focus: str = "general_review"
    insufficient_material: bool = False
    message: Optional[str] = None
    routed_through_adk: bool = True


class ExamExportFormat(str, Enum):
    MARKDOWN = "markdown"
    DOCX = "docx"
    HTML = "html"


class ExamExportRequest(CamelModel):
    exam: ExamResponse
    format: ExamExportFormat = ExamExportFormat.MARKDOWN
    include_answers: bool = True
    include_citations: bool = True
