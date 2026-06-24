import { QuoteIcon } from "lucide-react";

import type { Citation } from "../types/chat";
import { Badge } from "./ui/badge";

type SourceViewerProps = {
  citations: Citation[];
};

export function SourceViewer({ citations }: SourceViewerProps) {
  if (!citations.length) {
    return (
      <div className="rounded-lg border border-border bg-muted/45 p-4 text-sm text-muted-foreground">
        Citations selected from chat or exams appear here.
      </div>
    );
  }

  return (
    <div className="flex max-h-72 flex-col gap-3 overflow-y-auto pr-1">
      {citations.map((citation) => (
        <article key={citation.chunkId} className="rounded-lg border border-border bg-card p-3">
          <div className="mb-2 flex items-center justify-between gap-3">
            <Badge variant="outline">
              {citation.fileName}, page {citation.pageNumber}
            </Badge>
            {typeof citation.score === "number" ? <span className="text-xs text-muted-foreground">{citation.score.toFixed(2)}</span> : null}
          </div>
          <div className="flex gap-2 text-sm leading-6">
            <QuoteIcon className="mt-1 size-4 shrink-0 text-primary" />
            <p>{citation.excerpt}</p>
          </div>
        </article>
      ))}
    </div>
  );
}

