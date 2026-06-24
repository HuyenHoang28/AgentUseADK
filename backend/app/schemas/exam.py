from typing import Optional

from pydantic import Field

from app.schemas.common import CamelModel, Citation


class ExamGenerationRequest(CamelModel):
    document_ids: list[str] = Field(default_factory=list)
    topic: Optional[str] = Field(default=None, max_length=300)
    num_mcq: int = Field(default=5, ge=1, le=20)
    num_essay: int = Field(default=5, ge=1, le=20)
    session_id: str = "default"
    user_id: Optional[str] = None


class MultipleChoiceQuestion(CamelModel):
    question_id: str
    question: str
    options: dict[str, str]
    correct_option: str = Field(pattern="^[A-D]$")
    citations: list[Citation]


class EssayQuestion(CamelModel):
    question_id: str
    question: str
    citations: list[Citation]


class DetailedAnswer(CamelModel):
    question_id: str
    answer: str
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

