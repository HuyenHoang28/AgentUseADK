import { BrainCircuitIcon, DatabaseIcon, RefreshCwIcon } from "lucide-react";
import { useState } from "react";

import { ChatPanel } from "../components/ChatPanel";
import { DocumentList } from "../components/DocumentList";
import { ExamGenerator } from "../components/ExamGenerator";
import { SourceViewer } from "../components/SourceViewer";
import { StudyTools } from "../components/StudyTools";
import { UploadPanel } from "../components/UploadPanel";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { useChat } from "../hooks/useChat";
import { useDocuments } from "../hooks/useDocuments";
import type { Citation } from "../types/chat";

export default function Dashboard() {
  const { documents, error: documentError, isLoading, refresh, remove, upload } = useDocuments();
  const { ask, error: chatError, isPending, messages } = useChat();
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [activeCitations, setActiveCitations] = useState<Citation[]>([]);

  function toggleDocument(documentId: string) {
    setSelectedIds((current) =>
      current.includes(documentId) ? current.filter((item) => item !== documentId) : [...current, documentId],
    );
  }

  async function askWithSelection(message: string) {
    return ask(message, selectedIds);
  }

  return (
    <main className="paper-noise relative min-h-screen px-4 py-5 sm:px-6 lg:px-8">
      <div className="relative mx-auto flex max-w-[1800px] flex-col gap-5">
        <header className="grid gap-4 border-b border-foreground pb-5 lg:grid-cols-[1fr_auto] lg:items-end">
          <div className="flex flex-col gap-2">
            <div className="flex flex-wrap items-center gap-3">
              <Badge variant="secondary">ADK-first closed-loop RAG</Badge>
              <Badge variant="outline">No web search</Badge>
            </div>
            <div>
              <h1 className="font-display text-4xl font-bold leading-tight sm:text-5xl">EXAM AGENT</h1>
              <p className="mt-1 max-w-2xl text-muted-foreground">AI study assistant grounded in your own documents</p>
            </div>
          </div>
          <div className="source-ribbon min-h-16 rounded-lg border border-foreground p-3 text-primary-foreground">
            <div className="flex items-center gap-3">
              <BrainCircuitIcon className="size-6" />
              <div>
                <p className="text-sm font-semibold">Knowledge boundary</p>
                <p className="text-xs opacity-90">Uploaded files are the source of truth.</p>
              </div>
            </div>
          </div>
        </header>

        <section className="grid gap-5 xl:grid-cols-[390px_minmax(420px,1fr)_520px]">
          <div className="flex flex-col gap-5">
            <Card>
              <CardHeader>
                <CardTitle>Upload</CardTitle>
                <CardDescription>Preserve page metadata for citations.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                <UploadPanel onUpload={upload} />
                {documentError ? <p className="text-sm text-destructive">{documentError}</p> : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex-row items-center justify-between">
                <div className="flex flex-col gap-1">
                  <CardTitle>Documents</CardTitle>
                  <CardDescription>{documents.length} uploaded</CardDescription>
                </div>
                <Button aria-label="Refresh documents" size="icon" variant="outline" onClick={() => void refresh()}>
                  <RefreshCwIcon data-icon="inline-start" />
                </Button>
              </CardHeader>
              <CardContent>
                {isLoading ? (
                  <div className="rounded-lg border border-border bg-muted/45 p-4 text-sm text-muted-foreground">
                    Loading documents...
                  </div>
                ) : (
                  <DocumentList documents={documents} selectedIds={selectedIds} onToggle={toggleDocument} onDelete={remove} />
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Chat Q&A</CardTitle>
              <CardDescription>Ask academic questions only from uploaded materials.</CardDescription>
            </CardHeader>
            <CardContent>
              <ChatPanel messages={messages} isPending={isPending} onAsk={askWithSelection} onCitations={setActiveCitations} />
              {chatError ? <p className="mt-3 text-sm text-destructive">{chatError}</p> : null}
            </CardContent>
          </Card>

          <div className="flex flex-col gap-5">
            <Card>
              <CardHeader>
                <CardTitle>Exam Generator</CardTitle>
                <CardDescription>Default: 5 MCQ, 5 essay, detailed answer key.</CardDescription>
              </CardHeader>
              <CardContent>
                <ExamGenerator
                  documents={documents}
                  selectedIds={selectedIds}
                  onToggleDocument={toggleDocument}
                  onCitations={setActiveCitations}
                />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Practice Tools</CardTitle>
                <CardDescription>Flashcards and adaptive quiz from selected materials.</CardDescription>
              </CardHeader>
              <CardContent>
                <StudyTools documents={documents} selectedIds={selectedIds} onCitations={setActiveCitations} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex-row items-center gap-3">
                <div className="flex size-9 items-center justify-center rounded-md border border-border bg-muted">
                  <DatabaseIcon className="size-4" />
                </div>
                <div className="flex flex-col gap-1">
                  <CardTitle>Sources</CardTitle>
                  <CardDescription>Click citations to inspect chunks.</CardDescription>
                </div>
              </CardHeader>
              <CardContent>
                <SourceViewer citations={activeCitations} />
              </CardContent>
            </Card>
          </div>
        </section>
      </div>
    </main>
  );
}

