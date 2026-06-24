from app.schemas.common import Citation
from app.schemas.document import RetrievedChunk
from app.schemas.exam import (
    DetailedAnswer,
    EssayQuestion,
    ExamGenerationRequest,
    ExamResponse,
    MultipleChoiceQuestion,
)


INSUFFICIENT_EXAM_MESSAGE = "The uploaded documents do not contain enough content to generate the requested exam."


class ExamService:
    """Formats and validates grounded exam payloads.

    This service does not call Gemini. ADK remains responsible for agent
    orchestration; this helper only turns retrieved chunks into a stable
    structured payload for the API and UI.
    """

    def build_exam_from_chunks(
        self,
        request: ExamGenerationRequest,
        chunks: list[RetrievedChunk],
    ) -> ExamResponse:
        required = request.num_mcq + request.num_essay
        if len(chunks) < required:
            return ExamResponse(
                insufficient_material=True,
                message=INSUFFICIENT_EXAM_MESSAGE,
                markdown=f"## Insufficient material\n\n{INSUFFICIENT_EXAM_MESSAGE}",
            )

        citations = [self._citation(chunk) for chunk in chunks[:required]]
        section_a = self._build_mcq(request.num_mcq, chunks)
        essay_chunks = chunks[request.num_mcq : request.num_mcq + request.num_essay]
        section_b = [
            EssayQuestion(
                question_id=f"B{index + 1}",
                question=f"Explain the cited concept from {chunk.file_name}, page {chunk.page_number}.",
                citations=[self._citation(chunk)],
            )
            for index, chunk in enumerate(essay_chunks)
        ]
        section_c = self._build_answers(section_a, section_b, chunks)
        response = ExamResponse(
            section_a=section_a,
            section_b=section_b,
            section_c=section_c,
            citations=citations,
            markdown="",
        )
        response.markdown = self.to_markdown(response)
        return response

    def validate_exam_citations(self, exam: ExamResponse) -> bool:
        if exam.insufficient_material:
            return True
        questions_have_citations = all(item.citations for item in [*exam.section_a, *exam.section_b])
        answers_have_citations = all(item.citations for item in exam.section_c)
        return questions_have_citations and answers_have_citations

    def to_markdown(self, exam: ExamResponse) -> str:
        lines = [f"# {exam.title}", "", "## Section A: Multiple-choice questions"]
        for question in exam.section_a:
            lines.append(f"{question.question_id}. {question.question}")
            for key, option in question.options.items():
                lines.append(f"   {key}. {option}")
            lines.append(self._citation_line(question.citations))
            lines.append("")

        lines.append("## Section B: Essay questions")
        for question in exam.section_b:
            lines.append(f"{question.question_id}. {question.question}")
            lines.append(self._citation_line(question.citations))
            lines.append("")

        lines.append("## Section C: Detailed answer key")
        for answer in exam.section_c:
            lines.append(f"{answer.question_id}. {answer.answer}")
            lines.append(self._citation_line(answer.citations))
            lines.append("")
        return "\n".join(lines).strip()

    def _build_mcq(self, count: int, chunks: list[RetrievedChunk]) -> list[MultipleChoiceQuestion]:
        questions = []
        for index in range(count):
            chunk = chunks[index]
            distractors = [candidate for candidate in chunks if candidate.chunk_id != chunk.chunk_id][:3]
            options = [self._short_excerpt(chunk), *[self._short_excerpt(item) for item in distractors]]
            while len(options) < 4:
                options.append("No additional supported excerpt is available from the uploaded documents.")
            questions.append(
                MultipleChoiceQuestion(
                    question_id=f"A{index + 1}",
                    question=f"Which excerpt is supported by the cited source from {chunk.file_name}, page {chunk.page_number}?",
                    options=dict(zip(["A", "B", "C", "D"], options[:4])),
                    correct_option="A",
                    citations=[self._citation(chunk)],
                )
            )
        return questions

    def _build_answers(
        self,
        mcq_questions: list[MultipleChoiceQuestion],
        essay_questions: list[EssayQuestion],
        chunks: list[RetrievedChunk],
    ) -> list[DetailedAnswer]:
        answers: list[DetailedAnswer] = []
        chunk_by_id = {chunk.chunk_id: chunk for chunk in chunks}
        for question in mcq_questions:
            citation = question.citations[0]
            answers.append(
                DetailedAnswer(
                    question_id=question.question_id,
                    answer=f"Correct option: {question.correct_option}. {question.options[question.correct_option]}",
                    citations=[citation],
                )
            )
        for question in essay_questions:
            citation = question.citations[0]
            chunk = chunk_by_id[citation.chunk_id]
            answers.append(
                DetailedAnswer(
                    question_id=question.question_id,
                    answer=self._short_excerpt(chunk, limit=600),
                    citations=[citation],
                )
            )
        return answers

    def _citation(self, chunk: RetrievedChunk) -> Citation:
        return Citation(
            document_id=chunk.document_id,
            file_name=chunk.file_name,
            page_number=chunk.page_number,
            chunk_id=chunk.chunk_id,
            source_uri=chunk.source_uri,
            excerpt=self._short_excerpt(chunk, limit=320),
            score=chunk.score,
        )

    def _short_excerpt(self, chunk: RetrievedChunk, limit: int = 180) -> str:
        text = " ".join(chunk.chunk_text.split())
        if len(text) <= limit:
            return text
        return f"{text[: limit - 3].rstrip()}..."

    def _citation_line(self, citations: list[Citation]) -> str:
        values = [f"{item.file_name}, page {item.page_number}" for item in citations]
        return f"Citations: {', '.join(values)}"

