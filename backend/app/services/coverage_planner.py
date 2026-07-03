import re
from dataclasses import dataclass
from typing import Iterable, Optional

from app.schemas.document import RetrievedChunk


SENTENCE_RE = re.compile(r"(?<=[.!?。！？])\s+|\n+")
METADATA_RE = re.compile(
    r"\b(author|authors|citation|citations|source|sources|page|file|excerpt|"
    r"bibliography|references|copyright|license)\b|"
    r"(tác giả|nguồn|trích dẫn|tài liệu tham khảo|mục lục|bản quyền|giảng viên)",
    re.IGNORECASE,
)
CONCEPT_SPLIT_RE = re.compile(r"\s+(là|la|is|are|means|refers to|được hiểu là)\s+", re.IGNORECASE)

OBJECTIVES = [
    "definition",
    "concept_understanding",
    "comparison",
    "cause_effect",
    "process_steps",
    "application",
]
DIFFICULTIES = ["easy", "medium", "application"]


@dataclass(frozen=True)
class CoverageItem:
    coverage_id: str
    chunk: RetrievedChunk
    focus_text: str
    concept: str
    key_points: list[str]
    difficulty: str
    learning_objective: str


class CoveragePlanner:
    """Selects representative core-content chunks before question generation."""

    def plan(
        self,
        chunks: list[RetrievedChunk],
        count: int,
        topic: Optional[str] = None,
        difficulty_offset: int = 0,
    ) -> list[CoverageItem]:
        if count <= 0:
            return []

        candidates = [chunk for chunk in chunks if self._educational_score(chunk.chunk_text, topic) > 0]
        if not candidates:
            candidates = chunks

        ranked = sorted(
            candidates,
            key=lambda chunk: self._educational_score(chunk.chunk_text, topic),
            reverse=True,
        )
        selected = self._spread_by_document_page(ranked)[:count]

        items = []
        for index, chunk in enumerate(selected):
            key_points = self._key_points(chunk.chunk_text)
            focus_text = " ".join(key_points[:2]) or self._clean_text(chunk.chunk_text)
            items.append(
                CoverageItem(
                    coverage_id=f"C{index + 1}",
                    chunk=chunk,
                    focus_text=self._limit(focus_text, 520),
                    concept=self._concept_label(focus_text, topic),
                    key_points=[self._limit(point, 220) for point in key_points[:4]],
                    difficulty=DIFFICULTIES[(index + difficulty_offset) % len(DIFFICULTIES)],
                    learning_objective=OBJECTIVES[index % len(OBJECTIVES)],
                )
            )
        return items

    def _spread_by_document_page(self, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        buckets: dict[tuple[str, int], list[RetrievedChunk]] = {}
        for chunk in chunks:
            buckets.setdefault((chunk.document_id, chunk.page_number), []).append(chunk)

        ordered: list[RetrievedChunk] = []
        bucket_values = list(buckets.values())
        index = 0
        while True:
            added = False
            for bucket in bucket_values:
                if index < len(bucket):
                    ordered.append(bucket[index])
                    added = True
            if not added:
                break
            index += 1
        return ordered

    def _educational_score(self, text: str, topic: Optional[str]) -> int:
        cleaned = self._clean_text(text)
        if len(cleaned) < 40:
            return 0

        score = max(1, min(len(cleaned) // 120, 8))
        lowered = cleaned.lower()
        if topic and topic.lower() in lowered:
            score += 5
        if METADATA_RE.search(cleaned) and len(cleaned) < 320:
            score -= 5
        if any(marker in lowered for marker in [" là ", " is ", " gồm ", " includes ", " because ", " vì "]):
            score += 3
        if any(marker in lowered for marker in ["bước", "quy trình", "process", "step", "so sánh", "compare"]):
            score += 2
        return max(score, 0)

    def _key_points(self, text: str) -> list[str]:
        cleaned = self._clean_text(text)
        sentences = [self._clean_text(item) for item in SENTENCE_RE.split(cleaned)]
        useful = []
        seen = set()
        for sentence in sentences:
            if len(sentence) < 24:
                continue
            if METADATA_RE.search(sentence) and len(sentence) < 180:
                continue
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            useful.append(sentence)
        if useful:
            return useful
        return [self._limit(cleaned, 240)] if cleaned else []

    def _concept_label(self, text: str, topic: Optional[str]) -> str:
        if topic:
            return self._limit(topic.strip(), 80)

        cleaned = self._clean_text(text)
        match = CONCEPT_SPLIT_RE.search(cleaned)
        if match and match.start() >= 3:
            return self._limit(cleaned[: match.start()].strip(" :-"), 80)

        words = cleaned.split()
        if len(words) <= 8:
            return self._limit(cleaned, 80)
        return self._limit(" ".join(words[:8]).strip(" ,.;:"), 80)

    def _clean_text(self, value: str) -> str:
        return " ".join(value.split()).strip(" -•")

    def _limit(self, value: str, limit: int) -> str:
        cleaned = self._clean_text(value)
        if len(cleaned) <= limit:
            return cleaned
        return f"{cleaned[: limit - 3].rstrip()}..."


def coverage_chunks(items: Iterable[CoverageItem]) -> list[RetrievedChunk]:
    return [item.chunk for item in items]
