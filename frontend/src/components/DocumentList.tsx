import { FileTextIcon, Trash2Icon } from "lucide-react";

import { formatDate } from "../lib/utils";
import type { DocumentRecord } from "../types/document";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Separator } from "./ui/separator";

type DocumentListProps = {
  documents: DocumentRecord[];
  selectedIds: string[];
  onToggle: (documentId: string) => void;
  onDelete: (documentId: string) => Promise<void>;
};

const statusVariant = {
  uploading: "secondary",
  processing: "secondary",
  ready: "default",
  failed: "destructive",
  deleted: "outline",
} as const;

export function DocumentList({ documents, selectedIds, onToggle, onDelete }: DocumentListProps) {
  if (!documents.length) {
    return (
      <div className="rounded-lg border border-border bg-muted/45 p-4 text-sm text-muted-foreground">
        No documents uploaded yet.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {documents.map((document, index) => (
        <div key={document.documentId} className="flex flex-col gap-3">
          <div className="flex items-start gap-3">
            <input
              aria-label={`Select ${document.fileName}`}
              className="mt-1 size-4 accent-primary"
              type="checkbox"
              checked={selectedIds.includes(document.documentId)}
              onChange={() => onToggle(document.documentId)}
            />
            <div className="flex size-9 shrink-0 items-center justify-center rounded-md border border-border bg-card">
              <FileTextIcon className="size-4" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold">{document.fileName}</p>
              <p className="text-xs text-muted-foreground">
                {document.fileType.toUpperCase()} · {document.totalPages || "?"} pages · {formatDate(document.createdAt)}
              </p>
              {document.errorMessage ? <p className="mt-1 text-xs text-destructive">{document.errorMessage}</p> : null}
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <Badge variant={statusVariant[document.ingestStatus]}>{document.ingestStatus}</Badge>
              <Button
                aria-label={`Delete ${document.fileName}`}
                size="icon"
                variant="ghost"
                onClick={() => void onDelete(document.documentId)}
              >
                <Trash2Icon data-icon="inline-start" />
              </Button>
            </div>
          </div>
          {index < documents.length - 1 ? <Separator /> : null}
        </div>
      ))}
    </div>
  );
}

