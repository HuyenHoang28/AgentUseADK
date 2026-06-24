import { ClipboardCopyIcon, DownloadIcon, Loader2Icon } from "lucide-react";
import { FormEvent, useState } from "react";

import { generateExam } from "../lib/api";
import type { Citation } from "../types/chat";
import type { DocumentRecord } from "../types/document";
import type { ExamResponse } from "../types/exam";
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

export function ExamGenerator({ documents, selectedIds, onToggleDocument, onCitations }: ExamGeneratorProps) {
  const [topic, setTopic] = useState("");
  const [numMcq, setNumMcq] = useState(5);
  const [numEssay, setNumEssay] = useState(5);
  const [exam, setExam] = useState<ExamResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);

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

  function exportMarkdown() {
    if (!exam?.markdown) return;
    const blob = new Blob([exam.markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "exam-agent-practice-exam.md";
    anchor.click();
    URL.revokeObjectURL(url);
  }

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
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-display text-lg font-semibold">{exam.title}</h3>
              {exam.insufficientMaterial ? <p className="text-sm text-destructive">{exam.message}</p> : null}
            </div>
            <div className="flex items-center gap-2">
              <Button size="sm" variant="outline" onClick={() => void copyMarkdown()}>
                <ClipboardCopyIcon data-icon="inline-start" />
                Copy
              </Button>
              <Button size="sm" variant="outline" onClick={exportMarkdown}>
                <DownloadIcon data-icon="inline-start" />
                MD
              </Button>
            </div>
          </div>

          {!exam.insufficientMaterial ? (
            <div className="flex max-h-[520px] flex-col gap-4 overflow-y-auto pr-1 text-sm leading-6">
              <section className="flex flex-col gap-2">
                <h4 className="font-semibold">Section A</h4>
                {exam.sectionA.map((question) => (
                  <article key={question.questionId} className="rounded-lg border border-border bg-muted/35 p-3">
                    <p className="font-semibold">{question.questionId}. {question.question}</p>
                    <div className="mt-2 flex flex-col gap-1">
                      {Object.entries(question.options).map(([key, value]) => (
                        <p key={key}>{key}. {value}</p>
                      ))}
                    </div>
                    <CitationButton citations={question.citations} onCitations={onCitations} />
                  </article>
                ))}
              </section>
              <Separator />
              <section className="flex flex-col gap-2">
                <h4 className="font-semibold">Section B</h4>
                {exam.sectionB.map((question) => (
                  <article key={question.questionId} className="rounded-lg border border-border bg-muted/35 p-3">
                    <p className="font-semibold">{question.questionId}. {question.question}</p>
                    <CitationButton citations={question.citations} onCitations={onCitations} />
                  </article>
                ))}
              </section>
              <Separator />
              <section className="flex flex-col gap-2">
                <h4 className="font-semibold">Section C</h4>
                {exam.sectionC.map((answer) => (
                  <article key={answer.questionId} className="rounded-lg border border-border bg-card p-3">
                    <p><span className="font-semibold">{answer.questionId}.</span> {answer.answer}</p>
                    <CitationButton citations={answer.citations} onCitations={onCitations} />
                  </article>
                ))}
              </section>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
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

