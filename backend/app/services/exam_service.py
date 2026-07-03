from html import escape
from io import BytesIO

from app.schemas.common import Citation
from app.schemas.document import RetrievedChunk
from app.schemas.exam import (
    AdaptiveQuizQuestion,
    AdaptiveQuizRequest,
    AdaptiveQuizResponse,
    DetailedAnswer,
    EssayQuestion,
    ExamExportFormat,
    ExamExportRequest,
    ExamGenerationRequest,
    ExamResponse,
    Flashcard,
    FlashcardGenerationRequest,
    FlashcardSetResponse,
    MultipleChoiceQuestion,
    QuestionExplanation,
)
from app.services.coverage_planner import CoverageItem, CoveragePlanner
from app.services.question_quality_validator import QuestionQualityValidator


INSUFFICIENT_EXAM_MESSAGE = "The uploaded documents do not contain enough content to generate the requested exam."
INSUFFICIENT_STUDY_MESSAGE = "The uploaded documents do not contain enough content to build this study activity."
OPTION_KEYS = ["A", "B", "C", "D"]


class ExamService:
    """Formats and validates grounded exam and study payloads.

    This service does not call Gemini. ADK remains responsible for agent
    orchestration; this helper turns selected coverage items into stable
    structured payloads for local fallback, exports, and UI rendering.
    """

    def __init__(self):
        self.coverage_planner = CoveragePlanner()
        self.quality = QuestionQualityValidator()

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

        coverage = self.coverage_planner.plan(chunks, required, topic=request.topic)
        if len(coverage) < required:
            return ExamResponse(
                insufficient_material=True,
                message=INSUFFICIENT_EXAM_MESSAGE,
                markdown=f"## Insufficient material\n\n{INSUFFICIENT_EXAM_MESSAGE}",
            )

        mcq_items = coverage[: request.num_mcq]
        essay_items = coverage[request.num_mcq : request.num_mcq + request.num_essay]
        section_a = self._build_mcq_from_items(mcq_items, coverage)
        section_b = self._build_essay_from_items(essay_items)
        section_c = self._build_answers(section_a, section_b)
        response = ExamResponse(
            section_a=section_a,
            section_b=section_b,
            section_c=section_c,
            citations=[self._citation(item.chunk) for item in coverage[:required]],
            markdown="",
        )
        response.markdown = self.to_markdown(response)
        return response

    def build_flashcards_from_chunks(
        self,
        request: FlashcardGenerationRequest,
        chunks: list[RetrievedChunk],
    ) -> FlashcardSetResponse:
        if not chunks:
            return FlashcardSetResponse(
                insufficient_material=True,
                message=INSUFFICIENT_STUDY_MESSAGE,
            )

        selected = self.coverage_planner.plan(chunks, min(request.count, len(chunks)), topic=request.topic)
        cards = []
        for index, item in enumerate(selected, start=1):
            key_points = item.key_points[:3] or [item.focus_text]
            cards.append(
                Flashcard(
                    card_id=f"F{index}",
                    difficulty=item.difficulty,
                    learning_objective=item.learning_objective,
                    front=f"What should you remember about {item.concept}?",
                    back=self._short_text(key_points[0], limit=520),
                    key_points=key_points,
                    memory_hint=f"Focus on the core idea: {self._short_text(item.concept, 90)}.",
                    citations=[self._citation(item.chunk)],
                )
            )
        return FlashcardSetResponse(
            flashcards=cards,
            citations=[self._citation(item.chunk) for item in selected],
            insufficient_material=False,
        )

    def build_adaptive_quiz_from_chunks(
        self,
        request: AdaptiveQuizRequest,
        chunks: list[RetrievedChunk],
        focus: str = "general_review",
    ) -> AdaptiveQuizResponse:
        if not chunks:
            return AdaptiveQuizResponse(
                insufficient_material=True,
                message=INSUFFICIENT_STUDY_MESSAGE,
                focus=focus,
            )

        selected = self.coverage_planner.plan(chunks, min(request.count, len(chunks)), topic=request.topic, difficulty_offset=1)
        questions = []
        for index, item in enumerate(selected):
            options, correct_option = self._options_for_item(item, selected, index)
            explanation = self._mcq_explanation(item, options, correct_option)
            prompt = self._question_for_item(item)
            questions.append(
                AdaptiveQuizQuestion(
                    question_id=f"Q{index + 1}",
                    difficulty=item.difficulty,
                    learning_objective=item.learning_objective,
                    prompt=prompt,
                    options=options,
                    correct_option=correct_option,
                    explanation=explanation,
                    citations=[self._citation(item.chunk)],
                    focus_reason=focus,
                    source_weakness="missed_source" if focus == "weak_sources" else None,
                    review_tip=f"Review the core idea: {explanation.key_takeaway}",
                )
            )
        return AdaptiveQuizResponse(
            questions=questions,
            citations=[self._citation(item.chunk) for item in selected],
            focus=focus,
            insufficient_material=False,
        )

    def validate_exam_citations(self, exam: ExamResponse) -> bool:
        if exam.insufficient_material:
            return True
        questions_have_citations = all(item.citations for item in [*exam.section_a, *exam.section_b])
        answers_have_citations = all(item.citations for item in exam.section_c)
        return questions_have_citations and answers_have_citations

    def to_markdown(
        self,
        exam: ExamResponse,
        include_answers: bool = True,
        include_citations: bool = True,
    ) -> str:
        lines = [f"# {exam.title}", "", "## Section A: Multiple-choice questions"]
        for question in exam.section_a:
            lines.append(f"{question.question_id}. {question.question}")
            lines.append(f"   Difficulty: {question.difficulty} | Objective: {question.learning_objective}")
            for key, option in question.options.items():
                lines.append(f"   {key}. {option}")
            if include_answers and question.explanation:
                lines.extend([
                    "",
                    f"   Correct answer: {question.correct_option}",
                    f"   Why correct: {question.explanation.correct}",
                    "   Why other options are wrong:",
                ])
                for key, value in question.explanation.incorrect.items():
                    lines.append(f"   - {key}: {value}")
                lines.append(f"   Key takeaway: {question.explanation.key_takeaway}")
            if include_citations:
                lines.append(f"   {self._citation_line(question.citations)}")
            lines.append("")

        lines.append("## Section B: Essay questions")
        for question in exam.section_b:
            lines.append(f"{question.question_id}. {question.question}")
            lines.append(f"   Difficulty: {question.difficulty} | Objective: {question.learning_objective}")
            if include_answers:
                lines.append("   Suggested outline:")
                for item in question.outline:
                    lines.append(f"   - {item}")
                lines.append("   Key points:")
                for item in question.key_points:
                    lines.append(f"   - {item}")
                if question.sample_answer:
                    lines.append(f"   Sample answer: {question.sample_answer}")
            if include_citations:
                lines.append(f"   {self._citation_line(question.citations)}")
            lines.append("")

        if include_answers:
            lines.append("## Section C: Detailed answer key")
            for answer in exam.section_c:
                lines.append(f"{answer.question_id}. {answer.answer}")
                if answer.explanation:
                    lines.append(f"   Key takeaway: {answer.explanation.key_takeaway}")
                for item in answer.key_points:
                    lines.append(f"   - {item}")
                if include_citations:
                    lines.append(f"   {self._citation_line(answer.citations)}")
                lines.append("")
        return "\n".join(lines).strip()

    def export_exam(self, request: ExamExportRequest) -> tuple[bytes, str, str]:
        if request.format == ExamExportFormat.DOCX:
            return (
                self._to_docx(request.exam, request.include_answers, request.include_citations),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "exam-agent-practice-exam.docx",
            )
        if request.format == ExamExportFormat.HTML:
            html = self._to_html(request.exam, request.include_answers, request.include_citations)
            return html.encode("utf-8"), "text/html; charset=utf-8", "exam-agent-practice-exam.html"

        markdown = self.to_markdown(request.exam, request.include_answers, request.include_citations)
        return markdown.encode("utf-8"), "text/markdown; charset=utf-8", "exam-agent-practice-exam.md"

    def _build_mcq_from_items(
        self,
        items: list[CoverageItem],
        all_items: list[CoverageItem],
    ) -> list[MultipleChoiceQuestion]:
        questions = []
        for index, item in enumerate(items):
            options, correct_option = self._options_for_item(item, all_items, index)
            question = self._question_for_item(item)
            if not self.quality.validate_question_text(question):
                question = "Which statement best captures the core concept?"
            questions.append(
                MultipleChoiceQuestion(
                    question_id=f"A{index + 1}",
                    difficulty=item.difficulty,
                    learning_objective=item.learning_objective,
                    question=question,
                    options=options,
                    correct_option=correct_option,
                    explanation=self._mcq_explanation(item, options, correct_option),
                    citations=[self._citation(item.chunk)],
                )
            )
        return questions

    def _build_essay_from_items(self, items: list[CoverageItem]) -> list[EssayQuestion]:
        questions = []
        for index, item in enumerate(items):
            key_points = item.key_points[:4] or [item.focus_text]
            outline = [
                f"State the concept or context of {item.concept}.",
                "Present the main ideas in a logical order.",
                "Explain why these ideas matter in the lesson content.",
                "Conclude with a short takeaway or application.",
            ]
            sample_answer = self._sample_answer(item)
            questions.append(
                EssayQuestion(
                    question_id=f"B{index + 1}",
                    difficulty=item.difficulty if item.difficulty != "easy" else "medium",
                    learning_objective=item.learning_objective,
                    question=f"Analyze {item.concept} and explain the core ideas to remember.",
                    outline=outline,
                    key_points=key_points,
                    sample_answer=sample_answer,
                    citations=[self._citation(item.chunk)],
                )
            )
        return questions

    def _options_for_item(
        self,
        item: CoverageItem,
        all_items: list[CoverageItem],
        index: int,
    ) -> tuple[dict[str, str], str]:
        correct_statement = self.quality.clean_option(self._answer_statement(item))
        distractors = []
        for candidate in all_items:
            if candidate.coverage_id == item.coverage_id:
                continue
            distractor = self.quality.clean_option(self._answer_statement(candidate))
            if distractor and distractor != correct_statement and distractor not in distractors:
                distractors.append(distractor)
            if len(distractors) >= 3:
                break

        generic_distractors = [
            "Only the heading needs to be memorized; the concept itself is not important.",
            "This idea is unrelated to the concept being tested.",
            "The conditions and context can be ignored when applying this knowledge.",
        ]
        for distractor in generic_distractors:
            if len(distractors) >= 3:
                break
            if distractor != correct_statement:
                distractors.append(distractor)

        correct_index = index % len(OPTION_KEYS)
        values = distractors[:3]
        values.insert(correct_index, correct_statement)
        return dict(zip(OPTION_KEYS, values[:4])), OPTION_KEYS[correct_index]

    def _question_for_item(self, item: CoverageItem) -> str:
        concept = self._safe_concept(item.concept)
        templates = {
            "definition": f"Which statement best describes {concept}?",
            "concept_understanding": f"Which idea best captures the core meaning of {concept}?",
            "comparison": f"When comparing the lesson ideas, which statement best fits {concept}?",
            "cause_effect": f"Which cause-and-effect relationship best fits {concept}?",
            "process_steps": f"Which interpretation best matches the process or components related to {concept}?",
            "application": f"If you apply the knowledge about {concept}, which choice is most appropriate?",
        }
        return templates.get(item.learning_objective, f"Which statement is most accurate about {concept}?")

    def _mcq_explanation(
        self,
        item: CoverageItem,
        options: dict[str, str],
        correct_option: str,
    ) -> QuestionExplanation:
        correct_text = options[correct_option]
        incorrect = {
            key: "This option discusses a different idea or does not directly answer the question focus."
            for key in options
            if key != correct_option
        }
        return QuestionExplanation(
            correct=f"Option {correct_option} is correct because it matches the core idea: {correct_text}",
            incorrect=incorrect,
            key_takeaway=self._short_text(item.key_points[0] if item.key_points else item.focus_text, 240),
        )

    def _build_answers(
        self,
        mcq_questions: list[MultipleChoiceQuestion],
        essay_questions: list[EssayQuestion],
    ) -> list[DetailedAnswer]:
        answers: list[DetailedAnswer] = []
        for question in mcq_questions:
            answer = f"Correct answer: {question.correct_option}. {question.options[question.correct_option]}"
            answers.append(
                DetailedAnswer(
                    question_id=question.question_id,
                    answer=answer,
                    explanation=question.explanation,
                    citations=question.citations,
                )
            )
        for question in essay_questions:
            answers.append(
                DetailedAnswer(
                    question_id=question.question_id,
                    answer=question.sample_answer or "Use the suggested outline and include the required key points.",
                    outline=question.outline,
                    key_points=question.key_points,
                    sample_answer=question.sample_answer,
                    citations=question.citations,
                )
            )
        return answers

    def _to_docx(self, exam: ExamResponse, include_answers: bool, include_citations: bool) -> bytes:
        from docx import Document

        document = Document()
        document.add_heading(exam.title, level=1)
        document.add_heading("Section A: Multiple-choice questions", level=2)
        for question in exam.section_a:
            document.add_paragraph(f"{question.question_id}. {question.question}")
            for key, option in question.options.items():
                document.add_paragraph(f"{key}. {option}", style="List Bullet")
            if include_answers and question.explanation:
                document.add_paragraph(f"Correct answer: {question.correct_option}")
                document.add_paragraph(f"Why correct: {question.explanation.correct}")
                document.add_paragraph(f"Key takeaway: {question.explanation.key_takeaway}")
            if include_citations:
                document.add_paragraph(self._citation_line(question.citations))

        document.add_heading("Section B: Essay questions", level=2)
        for question in exam.section_b:
            document.add_paragraph(f"{question.question_id}. {question.question}")
            if include_answers:
                document.add_paragraph("Suggested outline:")
                for item in question.outline:
                    document.add_paragraph(item, style="List Bullet")
                if question.sample_answer:
                    document.add_paragraph(f"Sample answer: {question.sample_answer}")
            if include_citations:
                document.add_paragraph(self._citation_line(question.citations))

        if include_answers:
            document.add_heading("Section C: Detailed answer key", level=2)
            for answer in exam.section_c:
                document.add_paragraph(f"{answer.question_id}. {answer.answer}")
                for item in answer.key_points:
                    document.add_paragraph(item, style="List Bullet")
                if include_citations:
                    document.add_paragraph(self._citation_line(answer.citations))

        buffer = BytesIO()
        document.save(buffer)
        return buffer.getvalue()

    def _to_html(self, exam: ExamResponse, include_answers: bool, include_citations: bool) -> str:
        sections = [
            "<!doctype html>",
            "<html><head><meta charset='utf-8'>",
            "<title>EXAM AGENT Practice Exam</title>",
            "<style>body{font-family:Arial,sans-serif;max-width:860px;margin:40px auto;line-height:1.55;color:#1f2933}h1,h2{color:#111827}.question{margin:18px 0;padding-bottom:12px;border-bottom:1px solid #e5e7eb}.meta,.citation{font-size:12px;color:#52606d}.answer{background:#f8fafc;border:1px solid #e5e7eb;border-radius:8px;padding:12px;margin-top:10px}@media print{body{margin:18mm}.no-print{display:none}}</style>",
            "</head><body>",
            "<button class='no-print' onclick='window.print()'>Print / Save as PDF</button>",
            f"<h1>{escape(exam.title)}</h1>",
            "<h2>Section A: Multiple-choice questions</h2>",
        ]
        for question in exam.section_a:
            sections.append("<div class='question'>")
            sections.append(f"<p><strong>{escape(question.question_id)}.</strong> {escape(question.question)}</p>")
            sections.append(f"<p class='meta'>{escape(question.difficulty)} / {escape(question.learning_objective)}</p>")
            sections.append("<ol type='A'>")
            for option in question.options.values():
                sections.append(f"<li>{escape(option)}</li>")
            sections.append("</ol>")
            if include_answers and question.explanation:
                sections.append("<div class='answer'>")
                sections.append(f"<p><strong>Correct:</strong> {escape(question.correct_option)}</p>")
                sections.append(f"<p>{escape(question.explanation.correct)}</p>")
                sections.append(f"<p><strong>Key takeaway:</strong> {escape(question.explanation.key_takeaway)}</p>")
                sections.append("</div>")
            if include_citations:
                sections.append(f"<p class='citation'>{escape(self._citation_line(question.citations))}</p>")
            sections.append("</div>")

        sections.append("<h2>Section B: Essay questions</h2>")
        for question in exam.section_b:
            sections.append("<div class='question'>")
            sections.append(f"<p><strong>{escape(question.question_id)}.</strong> {escape(question.question)}</p>")
            sections.append(f"<p class='meta'>{escape(question.difficulty)} / {escape(question.learning_objective)}</p>")
            if include_answers:
                sections.append("<div class='answer'><p><strong>Suggested outline</strong></p><ul>")
                for item in question.outline:
                    sections.append(f"<li>{escape(item)}</li>")
                sections.append("</ul>")
                if question.sample_answer:
                    sections.append(f"<p><strong>Sample answer:</strong> {escape(question.sample_answer)}</p>")
                sections.append("</div>")
            if include_citations:
                sections.append(f"<p class='citation'>{escape(self._citation_line(question.citations))}</p>")
            sections.append("</div>")

        sections.append("</body></html>")
        return "\n".join(sections)

    def _answer_statement(self, item: CoverageItem) -> str:
        source = item.key_points[0] if item.key_points else item.focus_text
        return self._short_text(source, 220)

    def _sample_answer(self, item: CoverageItem) -> str:
        points = item.key_points[:3] or [item.focus_text]
        return " ".join(points)

    def _safe_concept(self, value: str) -> str:
        if not value or self.quality.has_forbidden_question_terms(value):
            return "this core concept"
        return self._short_text(value, 90)

    def _citation(self, chunk: RetrievedChunk) -> Citation:
        return Citation(
            document_id=chunk.document_id,
            file_name=chunk.file_name,
            page_number=chunk.page_number,
            chunk_id=chunk.chunk_id,
            source_uri=chunk.source_uri,
            excerpt=self._short_text(chunk.chunk_text, limit=320),
            score=chunk.score,
        )

    def _short_text(self, value: str, limit: int = 180) -> str:
        text = " ".join(value.split())
        if len(text) <= limit:
            return text
        return f"{text[: limit - 3].rstrip()}..."

    def _short_excerpt(self, chunk: RetrievedChunk, limit: int = 180) -> str:
        return self._short_text(chunk.chunk_text, limit=limit)

    def _citation_line(self, citations: list[Citation]) -> str:
        values = [f"{item.file_name}, page {item.page_number}" for item in citations]
        return f"Citations: {', '.join(values)}"
