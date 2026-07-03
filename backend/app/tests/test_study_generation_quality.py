from app.schemas.document import RetrievedChunk
from app.schemas.exam import AdaptiveQuizRequest, ExamGenerationRequest, FlashcardGenerationRequest
from app.services.exam_service import ExamService


def _chunk(index: int, text: str) -> RetrievedChunk:
    return RetrievedChunk(
        document_id="doc-quality",
        file_name="quality-notes.txt",
        file_type="txt",
        page_number=index,
        chunk_id=f"doc-quality:p{index}:c1",
        chunk_text=text,
        source_uri="file://quality-notes.txt",
        score=1.0,
    )


def test_exam_questions_focus_on_core_content_not_source_metadata():
    chunks = [
        _chunk(1, "Distributed systems coordinate independent computers over a network to share resources and improve scalability."),
        _chunk(2, "Replication improves reliability because copies of data remain available when individual machines fail."),
        _chunk(3, "Caching reduces repeated computation and network calls by storing frequently requested results near the user."),
        _chunk(4, "Consensus protocols help nodes agree on a value even when communication delays or failures occur."),
    ]

    exam = ExamService().build_exam_from_chunks(
        ExamGenerationRequest(num_mcq=2, num_essay=1),
        chunks,
    )

    forbidden = ("citation", "source", "page", "file", "author", "excerpt")
    assert exam.insufficient_material is False
    assert len(exam.section_a) == 2
    assert all(question.explanation for question in exam.section_a)
    assert all(question.difficulty for question in exam.section_a)
    assert all(question.learning_objective for question in exam.section_a)
    assert all(not any(term in question.question.lower() for term in forbidden) for question in exam.section_a)
    assert all("Which excerpt" not in question.question for question in exam.section_a)

    essay = exam.section_b[0]
    assert essay.outline
    assert essay.key_points
    assert essay.sample_answer
    assert not any(term in essay.question.lower() for term in forbidden)


def test_flashcards_and_adaptive_quiz_have_structured_study_fields():
    chunks = [
        _chunk(1, "A process is a running program with its own address space and operating system resources."),
        _chunk(2, "A thread is a lightweight execution unit that runs inside a process and shares process resources."),
        _chunk(3, "Scheduling decides which process or thread receives CPU time, improving responsiveness and fairness."),
    ]
    service = ExamService()

    cards = service.build_flashcards_from_chunks(FlashcardGenerationRequest(count=2), chunks)
    assert cards.insufficient_material is False
    assert len(cards.flashcards) == 2
    assert all(card.key_points for card in cards.flashcards)
    assert all("source" not in card.front.lower() for card in cards.flashcards)

    quiz = service.build_adaptive_quiz_from_chunks(AdaptiveQuizRequest(count=2), chunks)
    assert quiz.insufficient_material is False
    assert len(quiz.questions) == 2
    assert all(question.explanation for question in quiz.questions)
    assert all(question.review_tip for question in quiz.questions)
    assert all("source" not in question.prompt.lower() for question in quiz.questions)
