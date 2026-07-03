import re


FORBIDDEN_QUESTION_RE = re.compile(
    r"\b(citation|citations|source|sources|page|file|author|authors|excerpt|"
    r"trang|nguon|tac gia|trich dan|doan trich)\b",
    re.IGNORECASE,
)


class QuestionQualityValidator:
    """Small deterministic checks for generated study questions."""

    def has_forbidden_question_terms(self, value: str) -> bool:
        return bool(FORBIDDEN_QUESTION_RE.search(value))

    def validate_question_text(self, value: str) -> bool:
        return bool(value.strip()) and not self.has_forbidden_question_terms(value)

    def option_is_too_long(self, value: str, max_chars: int = 260) -> bool:
        return len(" ".join(value.split())) > max_chars

    def clean_option(self, value: str, max_chars: int = 220) -> str:
        cleaned = " ".join(value.split()).strip()
        if len(cleaned) <= max_chars:
            return cleaned
        return f"{cleaned[: max_chars - 3].rstrip()}..."
