import { ClipboardCopyIcon, DownloadIcon, FileTextIcon, Loader2Icon, PrinterIcon } from "lucide-react";
import { FormEvent, useState } from "react";

import { exportExamFile, generateExam } from "../lib/api";
import type { Citation } from "../types/chat";
import type { DocumentRecord } from "../types/document";
import type { DetailedAnswer, EssayQuestion, ExamExportFormat, ExamResponse, MultipleChoiceQuestion } from "../types/exam";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel, FieldSet, FieldLegend } from "./ui/field";
import { Input } from "./ui/input";
import { Separator } from "./ui/separator";

type ExamGeneratorProps = {
  documents: DocumentRecord[];
  selectedIds: string[];
  onToggleDocument: (documentId: string) => void;
  onCitations: (citations: Citation[]) => void;
};

const exportNames: Record<ExamExportFormat, string> = {
  markdown: "exam-agent-practice-exam.md",
  docx: "exam-agent-practice-exam.docx",
  html: "exam-agent-practice-exam.html",
};

export function ExamGenerator({ documents, selectedIds, onToggleDocument, onCitations }: ExamGeneratorProps) {
  const [topic, setTopic] = useState("");
  const [numMcq, setNumMcq] = useState(5);
  const [numEssay, setNumEssay] = useState(5);
  const [exam, setExam] = useState<ExamResponse | null>(null);
  const [includeAnswers, setIncludeAnswers] = useState(true);
  const [includeCitations, setIncludeCitations] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isExporting, setIsExporting] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setIsGenerating(true);
    try {
      const response = await generateExam({
        documentIds: selectedIds,
        topic: topic.trim() || undefined,
        numMcq,
        numEssay,
      });
      setExam(response);
      if (response.citations.length) onCitations(response.citations);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Exam generation failed");
    } finally {
      setIsGenerating(false);
    }
  }

  async function copyMarkdown() {
    if (!exam?.markdown) return;
    await navigator.clipboard.writeText(exam.markdown);
  }

  async function exportFile(format: ExamExportFormat) {
    if (!exam) return;
    setExportError(null);
    setIsExporting(true);
    try {
      const blob = await exportExamFile({ exam, format, includeAnswers, includeCitations });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = exportNames[format];
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setIsExporting(false);
    }
  }

  const answersById = new Map(exam?.sectionC.map((answer) => [answer.questionId, answer]) ?? []);

  return (
    <div className="flex flex-col gap-5">
      <form className="flex flex-col gap-4" onSubmit={submit}>
        <FieldGroup>
          <FieldSet>
            <FieldLegend>Documents</FieldLegend>
            <FieldDescription>Use all documents or select a focused subset.</FieldDescription>
            <div className="flex max-h-36 flex-col gap-2 overflow-y-auto rounded-lg border border-border bg-muted/45 p-3">
              {documents.length ? (
                documents.map((document) => (
                  <label key={document.documentId} className="flex items-center gap-2 text-sm">
                    <input
                      className="size-4 accent-primary"
                      type="checkbox"
                      checked={selectedIds.includes(document.documentId)}
                      onChange={() => onToggleDocument(document.documentId)}
                    />
                    <span className="truncate">{document.fileName}</span>
                  </label>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">Upload a document before generating an exam.</p>
              )}
            </div>
          </FieldSet>
          <Field>
            <FieldLabel htmlFor="topic">Topic</FieldLabel>
            <Input id="topic" placeholder="Optional focus area" value={topic} onChange={(event) => setTopic(event.target.value)} />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field>
              <FieldLabel htmlFor="num-mcq">MCQ</FieldLabel>
              <Input
                id="num-mcq"
                min={1}
                max={20}
                type="number"
                value={numMcq}
                onChange={(event) => setNumMcq(Number(event.target.value))}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="num-essay">Essay</FieldLabel>
              <Input
                id="num-essay"
                min={1}
                max={20}
                type="number"
                value={numEssay}
                onChange={(event) => setNumEssay(Number(event.target.value))}
              />
            </Field>
          </div>
        </FieldGroup>
        {error ? <p className="text-sm text-destructive">{error}</p> : null}
        <Button disabled={isGenerating || !documents.length} type="submit">
          {isGenerating ? <Loader2Icon data-icon="inline-start" className="animate-spin" /> : null}
          Generate Exam
        </Button>
      </form>

      {exam ? (
        <div className="flex flex-col gap-4 border-t border-border pt-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-display text-lg font-semibold">{exam.title}</h3>
                <Badge variant={exam.routedThroughAdk ? "secondary" : "outline"}>{exam.routedThroughAdk ? "ADK" : "Local"}</Badge>
              </div>
              {exam.insufficientMaterial ? <p className="text-sm text-destructive">{exam.message}</p> : null}
            </div>
            <div className="flex flex-col items-start gap-2 sm:items-end">
              <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                <label className="flex items-center gap-2">
                  <input className="size-4 accent-primary" type="checkbox" checked={includeAnswers} onChange={(event) => setIncludeAnswers(event.target.checked)} />
                  Answers
                </label>
                <label className="flex items-center gap-2">
                  <input className="size-4 accent-primary" type="checkbox" checked={includeCitations} onChange={(event) => setIncludeCitations(event.target.checked)} />
                  Citations
                </label>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button size="sm" variant="outline" onClick={() => void copyMarkdown()}>
                  <ClipboardCopyIcon data-icon="inline-start" />
                  Copy
                </Button>
                <Button disabled={isExporting} size="sm" variant="outline" onClick={() => void exportFile("markdown")}>
                  <DownloadIcon data-icon="inline-start" />
                  MD
                </Button>
                <Button disabled={isExporting} size="sm" variant="outline" onClick={() => void exportFile("docx")}>
                  <FileTextIcon data-icon="inline-start" />
                  DOCX
                </Button>
                <Button disabled={isExporting} size="sm" variant="outline" onClick={() => void exportFile("html")}>
                  <PrinterIcon data-icon="inline-start" />
                  PDF
                </Button>
              </div>
              {exportError ? <p className="text-xs text-destructive">{exportError}</p> : null}
            </div>
          </div>

          {!exam.insufficientMaterial ? (
            <div className="flex max-h-[620px] flex-col gap-5 overflow-y-auto pr-1 text-sm leading-6">
              <section className="flex flex-col gap-3">
                <h4 className="font-semibold">Section A: Multiple-choice questions</h4>
                {exam.sectionA.map((question) => (
                  <McqCard key={question.questionId} question={question} answer={answersById.get(question.questionId)} onCitations={onCitations} />
                ))}
              </section>
              <Separator />
              <section className="flex flex-col gap-3">
                <h4 className="font-semibold">Section B: Essay questions</h4>
                {exam.sectionB.map((question) => (
                  <EssayCard key={question.questionId} question={question} answer={answersById.get(question.questionId)} onCitations={onCitations} />
                ))}
              </section>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function McqCard({ question, answer, onCitations }: { question: MultipleChoiceQuestion; answer?: DetailedAnswer; onCitations: (citations: Citation[]) => void }) {
  const explanation = question.explanation ?? answer?.explanation;
  return (
    <article className="rounded-lg border border-border bg-muted/35 p-3">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline">{question.questionId}</Badge>
        <MetaBadges difficulty={question.difficulty} objective={question.learningObjective} />
      </div>
      <p className="mt-3 font-semibold">{question.question}</p>
      <div className="mt-3 flex flex-col gap-2">
        {Object.entries(question.options).map(([key, value]) => (
          <div key={key} className="rounded-md border border-border bg-card px-3 py-2">
            <span className="font-semibold">{key}.</span> {value}
          </div>
        ))}
      </div>
      {explanation ? (
        <div className="mt-3 rounded-lg border border-border bg-card p-3">
          <p className="font-semibold">Correct answer: {question.correctOption}</p>
          <p className="mt-1 text-muted-foreground">{explanation.correct}</p>
          {Object.keys(explanation.incorrect).length ? (
            <div className="mt-3">
              <p className="font-semibold">Why other options are wrong</p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-muted-foreground">
                {Object.entries(explanation.incorrect).map(([key, value]) => (
                  <li key={key}><span className="font-semibold">{key}:</span> {value}</li>
                ))}
              </ul>
            </div>
          ) : null}
          <p className="mt-3"><span className="font-semibold">Key takeaway:</span> {explanation.keyTakeaway}</p>
        </div>
      ) : null}
      <CitationButton citations={question.citations} onCitations={onCitations} />
    </article>
  );
}

function EssayCard({ question, answer, onCitations }: { question: EssayQuestion; answer?: DetailedAnswer; onCitations: (citations: Citation[]) => void }) {
  const outline = question.outline?.length ? question.outline : answer?.outline ?? [];
  const keyPoints = question.keyPoints?.length ? question.keyPoints : answer?.keyPoints ?? [];
  const sampleAnswer = question.sampleAnswer ?? answer?.sampleAnswer ?? answer?.answer;
  return (
    <article className="rounded-lg border border-border bg-muted/35 p-3">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline">{question.questionId}</Badge>
        <MetaBadges difficulty={question.difficulty} objective={question.learningObjective} />
      </div>
      <p className="mt-3 font-semibold">{question.question}</p>
      <div className="mt-3 grid gap-3 lg:grid-cols-2">
        {outline.length ? (
          <StructuredList title="Suggested outline" items={outline} />
        ) : null}
        {keyPoints.length ? (
          <StructuredList title="Required key points" items={keyPoints} />
        ) : null}
      </div>
      {sampleAnswer ? (
        <div className="mt-3 rounded-lg border border-border bg-card p-3">
          <p className="font-semibold">Sample answer</p>
          <p className="mt-1 text-muted-foreground">{sampleAnswer}</p>
        </div>
      ) : null}
      <CitationButton citations={question.citations} onCitations={onCitations} />
    </article>
  );
}

function StructuredList({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="rounded-lg border border-border bg-card p-3">
      <p className="font-semibold">{title}</p>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-muted-foreground">
        {items.map((item) => <li key={item}>{item}</li>)}
      </ul>
    </div>
  );
}

function MetaBadges({ difficulty, objective }: { difficulty?: string; objective?: string }) {
  return (
    <>
      {difficulty ? <Badge variant="secondary">{formatMeta(difficulty)}</Badge> : null}
      {objective ? <Badge variant="outline">{formatMeta(objective)}</Badge> : null}
    </>
  );
}

function CitationButton({ citations, onCitations }: { citations: Citation[]; onCitations: (citations: Citation[]) => void }) {
  return (
    <button className="mt-3 text-left" type="button" onClick={() => onCitations(citations)}>
      <Badge variant="secondary">
        {citations[0]?.fileName}, p.{citations[0]?.pageNumber}
      </Badge>
    </button>
  );
}

function formatMeta(value: string) {
  return value.replaceAll("_", " ");
}
