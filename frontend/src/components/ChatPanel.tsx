import { SendIcon } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";

import type { Citation, ChatMessage } from "../types/chat";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Textarea } from "./ui/textarea";

type ChatPanelProps = {
  messages: ChatMessage[];
  isPending: boolean;
  onAsk: (message: string) => Promise<Citation[]>;
  onCitations: (citations: Citation[]) => void;
};

export function ChatPanel({ messages, isPending, onAsk, onCitations }: ChatPanelProps) {
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || isPending) return;
    setDraft("");
    const citations = await onAsk(message);
    if (citations.length) onCitations(citations);
  }

  return (
    <div className="flex h-[680px] min-h-0 flex-col gap-4">
      <div className="flex-1 overflow-y-auto pr-1">
        <div className="flex flex-col gap-3">
          {messages.map((message) => (
            <article
              key={message.id}
              className={[
                "max-w-[88%] rounded-lg border p-3 text-sm leading-6",
                message.role === "user"
                  ? "ml-auto border-primary bg-primary text-primary-foreground"
                  : "mr-auto border-border bg-card",
              ].join(" ")}
            >
              <p className="whitespace-pre-wrap">{message.text}</p>
              {message.citations.length ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  {message.citations.map((citation) => (
                    <button
                      key={citation.chunkId}
                      className="focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                      type="button"
                      onClick={() => onCitations([citation])}
                    >
                      <Badge variant="secondary">
                        {citation.fileName}, p.{citation.pageNumber}
                      </Badge>
                    </button>
                  ))}
                </div>
              ) : null}
            </article>
          ))}
          <div ref={endRef} />
        </div>
      </div>
      <form className="flex flex-col gap-3 border-t border-border pt-4" onSubmit={submit}>
        <Textarea
          aria-label="Ask a document-grounded question"
          placeholder="Ask from your documents, or say hello..."
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground">Academic answers require retrieved citations.</p>
          <Button type="submit" disabled={isPending || !draft.trim()}>
            <SendIcon data-icon="inline-end" />
            Ask
          </Button>
        </div>
      </form>
    </div>
  );
}

