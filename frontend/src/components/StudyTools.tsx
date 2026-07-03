import { CheckCircle2Icon, LayersIcon, Loader2Icon, RefreshCwIcon, RotateCcwIcon, XCircleIcon } from "lucide-react";
import { FormEvent, useMemo, useState } from "react";

import { generateAdaptiveQuiz, generateFlashcards } from "../lib/api";
import type { Citation } from "../types/chat";
import type { DocumentRecord } from "../types/document";
import type { AdaptiveQuizAttempt, AdaptiveQuizQuestion, AdaptiveQuizResponse, FlashcardSetResponse, OptionKey } from "../types/exam";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "./ui/field";
import { Input } from "./ui/input";
import { Separator } from "./ui/separator";

type StudyToolsProps = {
  documents: DocumentRecord[];
  selectedIds: string[];
  onCitations: (citations: Citation[]) => void;
};

export function StudyTools({ documents, selectedIds, onCitations }: StudyToolsProps) {
  const [topic, setTopic] = useState("");
  const [flashcardCount, setFlashcardCount] = useState(8);
  const [quizCount, setQuizCount] = useState(5);
  const [flashcards, setFlashcards] = useState<FlashcardSetResponse | null>(null);
  const [cardIndex, setCardIndex] = useState(0);
  const [isRevealed, setIsRevealed] = useState(false);
  const [quiz, setQuiz] = useState<AdaptiveQuizResponse | null>(null);
  const [selectedOptions, setSelectedOptions] = useState<Record<string, OptionKey>>({});
  const [attempts, setAttempts] = useState<AdaptiveQuizAttempt[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoadingCards, setIsLoadingCards] = useState(false);
  const [isLoadingQuiz, setIsLoadingQuiz] = useState(false);

  const activeCard = flashcards?.flashcards[cardIndex] ?? null;
  const missedChunkIds = useMemo(
    () => attempts.filter((attempt) => !attempt.correct).map((attempt) => attempt.chunkId),
    [attempts],
  );
  const score = attempts.length ? attempts.filter((attempt) => attempt.correct).length : 0;

  async function submitFlashcards(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setIsLoadingCards(true);
    try {
      const response = await generateFlashcards({
        documentIds: selectedIds,
        topic: topic.trim() || undefined,
        count: flashcardCount,
      });
      setFlashcards(response);
      setCardIndex(0);
      setIsRevealed(false);
      if (response.citations.length) onCitations(response.citations);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Flashcard generation failed");
    } finally {
      setIsLoadingCards(false);
    }
  }

  async function startQuiz(incorrectChunkIds: string[] = []) {
    setError(null);
    setIsLoadingQuiz(true);
    try {
      const response = await generateAdaptiveQuiz({
        documentIds: selectedIds,
        topic: topic.trim() || undefined,
        count: quizCount,
        incorrectChunkIds,
        previousAttempts: attempts,
      });
      setQuiz(response);
      setSelectedOptions({});
      setAttempts([]);
      if (response.citations.length) onCitations(response.citations);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Adaptive quiz generation failed");
    } finally {
      setIsLoadingQuiz(false);
    }
  }

  function submitQuiz() {
    if (!quiz) return;
    const nextAttempts = quiz.questions.map((question) => {
      const selectedOption = selectedOptions[question.questionId];
      return {
        questionId: question.questionId,
        chunkId: question.citations[0]?.chunkId ?? "",
        selectedOption,
        correct: selectedOption === question.correctOption,
      };
    });
    setAttempts(nextAttempts);
  }

  function moveCard(step: number) {
    if (!flashcards?.flashcards.length) return;
    setCardIndex((current) => (current + step + flashcards.flashcards.length) % flashcards.flashcards.length);
    setIsRevealed(false);
  }

  return (
    <div className="flex flex-col gap-5">
      <FieldGroup>
        <Field>
          <FieldLabel htmlFor="study-topic">Focus topic</FieldLabel>
          <Input id="study-topic" placeholder="Optional topic" value={topic} onChange={(event) => setTopic(event.target.value)} />
        </Field>
      </FieldGroup>

      <section className="flex flex-col gap-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <LayersIcon className="size-4" />
            <h3 className="font-semibold">Flashcards</h3>
          </div>
          {flashcards ? <Badge variant={flashcards.routedThroughAdk ? "secondary" : "outline"}>{flashcards.routedThroughAdk ? "ADK" : "Local"}</Badge> : null}
        </div>
        <form className="grid gap-3 sm:grid-cols-[1fr_auto]" onSubmit={submitFlashcards}>
          <Field>
            <FieldLabel htmlFor="flashcard-count">Cards</FieldLabel>
            <Input
              id="flashcard-count"
              min={1}
              max={50}
              type="number"
              value={flashcardCount}
              onChange={(event) => setFlashcardCount(Number(event.target.value))}
            />
          </Field>
          <Button className="self-end" disabled={isLoadingCards || !documents.length} type="submit">
            {isLoadingCards ? <Loader2Icon data-icon="inline-start" className="animate-spin" /> : null}
            Create
          </Button>
        </form>
        {activeCard ? (
          <article className="flex min-h-44 flex-col justify-between gap-4 rounded-lg border border-border bg-muted/35 p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="mb-2 flex flex-wrap gap-2">
                  {activeCard.difficulty ? <Badge variant="secondary">{formatMeta(activeCard.difficulty)}</Badge> : null}
                  {activeCard.learningObjective ? <Badge variant="outline">{formatMeta(activeCard.learningObjective)}</Badge> : null}
                </div>
                <p className="text-sm font-semibold">{activeCard.cardId}. {activeCard.front}</p>
              </div>
              <button type="button" onClick={() => onCitations(activeCard.citations)}>
                <Badge variant="secondary">p.{activeCard.citations[0]?.pageNumber}</Badge>
              </button>
            </div>
            {isRevealed ? (
              <div className="rounded-lg border border-border bg-card p-3 text-sm leading-6">
                <p><span className="font-semibold">Short answer:</span> {activeCard.back}</p>
                {activeCard.keyPoints?.length ? (
                  <div className="mt-2">
                    <p className="font-semibold">Key points</p>
                    <ul className="list-disc pl-5 text-muted-foreground">
                      {activeCard.keyPoints.map((point) => <li key={point}>{point}</li>)}
                    </ul>
                  </div>
                ) : null}
                {activeCard.memoryHint ? <p className="mt-2 text-muted-foreground"><span className="font-semibold">Memory hint:</span> {activeCard.memoryHint}</p> : null}
              </div>
            ) : (
              <p className="text-sm leading-6 text-muted-foreground">Reveal the answer when ready.</p>
            )}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => moveCard(-1)}>Prev</Button>
                <Button size="sm" variant="outline" onClick={() => moveCard(1)}>Next</Button>
              </div>
              <Button size="sm" onClick={() => setIsRevealed((current) => !current)}>
                <RotateCcwIcon data-icon="inline-start" />
                {isRevealed ? "Hide" : "Reveal"}
              </Button>
            </div>
          </article>
        ) : flashcards?.insufficientMaterial ? (
          <p className="text-sm text-destructive">{flashcards.message}</p>
        ) : null}
      </section>

      <Separator />

      <section className="flex flex-col gap-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <RefreshCwIcon className="size-4" />
            <h3 className="font-semibold">Adaptive Quiz</h3>
          </div>
          {quiz ? <Badge variant={quiz.routedThroughAdk ? "secondary" : "outline"}>{quiz.routedThroughAdk ? "ADK" : quiz.focus === "weak_sources" ? "Weak focus" : "Local"}</Badge> : null}
        </div>
        <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
          <Field>
            <FieldLabel htmlFor="quiz-count">Questions</FieldLabel>
            <FieldDescription>{missedChunkIds.length ? `${missedChunkIds.length} missed source${missedChunkIds.length > 1 ? "s" : ""}` : "General review"}</FieldDescription>
            <Input
              id="quiz-count"
              min={1}
              max={20}
              type="number"
              value={quizCount}
              onChange={(event) => setQuizCount(Number(event.target.value))}
            />
          </Field>
          <div className="flex items-end gap-2">
            <Button disabled={isLoadingQuiz || !documents.length} type="button" onClick={() => void startQuiz()}>
              {isLoadingQuiz ? <Loader2Icon data-icon="inline-start" className="animate-spin" /> : null}
              Start
            </Button>
            <Button disabled={isLoadingQuiz || !missedChunkIds.length} type="button" variant="outline" onClick={() => void startQuiz(missedChunkIds)}>
              Adapt
            </Button>
          </div>
        </div>

        {quiz?.insufficientMaterial ? <p className="text-sm text-destructive">{quiz.message}</p> : null}
        {quiz?.questions.length ? (
          <div className="flex max-h-[520px] flex-col gap-3 overflow-y-auto pr-1 text-sm">
            {quiz.questions.map((question) => (
              <AdaptiveQuestionCard
                key={question.questionId}
                question={question}
                attempt={attempts.find((item) => item.questionId === question.questionId)}
                selectedOption={selectedOptions[question.questionId]}
                onSelect={(option) => setSelectedOptions((current) => ({ ...current, [question.questionId]: option }))}
                onCitations={onCitations}
              />
            ))}
          </div>
        ) : null}
        {quiz?.questions.length ? (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">{attempts.length ? `Score: ${score}/${attempts.length}` : "Not submitted"}</p>
            <Button disabled={Object.keys(selectedOptions).length < quiz.questions.length} type="button" onClick={submitQuiz}>
              Submit Quiz
            </Button>
          </div>
        ) : null}
        {error ? <p className="text-sm text-destructive">{error}</p> : null}
      </section>
    </div>
  );
}

function AdaptiveQuestionCard({
  question,
  attempt,
  selectedOption,
  onSelect,
  onCitations,
}: {
  question: AdaptiveQuizQuestion;
  attempt?: AdaptiveQuizAttempt;
  selectedOption?: OptionKey;
  onSelect: (option: OptionKey) => void;
  onCitations: (citations: Citation[]) => void;
}) {
  return (
    <article className="rounded-lg border border-border bg-muted/35 p-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="mb-2 flex flex-wrap gap-2">
            <Badge variant="outline">{question.questionId}</Badge>
            {question.difficulty ? <Badge variant="secondary">{formatMeta(question.difficulty)}</Badge> : null}
            {question.learningObjective ? <Badge variant="outline">{formatMeta(question.learningObjective)}</Badge> : null}
          </div>
          <p className="font-semibold">{question.prompt}</p>
        </div>
        {attempt ? (
          attempt.correct ? <CheckCircle2Icon className="size-4 text-primary" /> : <XCircleIcon className="size-4 text-destructive" />
        ) : null}
      </div>
      <div className="mt-3 flex flex-col gap-2">
        {Object.entries(question.options).map(([key, value]) => {
          const optionKey = key as OptionKey;
          const isCorrect = attempt && optionKey === question.correctOption;
          const isWrongSelection = attempt && selectedOption === optionKey && optionKey !== question.correctOption;
          return (
            <label
              key={key}
              className={[
                "flex gap-2 rounded-md border px-3 py-2",
                isCorrect ? "border-primary bg-secondary" : isWrongSelection ? "border-destructive bg-card" : "border-border bg-card",
              ].join(" ")}
            >
              <input
                className="mt-1 size-4 accent-primary"
                name={question.questionId}
                type="radio"
                checked={selectedOption === optionKey}
                onChange={() => onSelect(optionKey)}
              />
              <span>{key}. {value}</span>
            </label>
          );
        })}
      </div>
      {attempt && question.explanation ? (
        <div className="mt-3 rounded-lg border border-border bg-card p-3 leading-6">
          <p className="font-semibold">Correct answer: {question.correctOption}</p>
          <p className="mt-1 text-muted-foreground">{question.explanation.correct}</p>
          <p className="mt-2"><span className="font-semibold">Key takeaway:</span> {question.explanation.keyTakeaway}</p>
          {question.reviewTip ? <p className="mt-2 text-muted-foreground"><span className="font-semibold">Review tip:</span> {question.reviewTip}</p> : null}
        </div>
      ) : null}
      <button className="mt-3 text-left" type="button" onClick={() => onCitations(question.citations)}>
        <Badge variant="secondary">{question.citations[0]?.fileName}, p.{question.citations[0]?.pageNumber}</Badge>
      </button>
    </article>
  );
}

function formatMeta(value: string) {
  return value.replaceAll("_", " ");
}
