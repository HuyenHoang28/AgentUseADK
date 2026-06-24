import { useState, useTransition } from "react";

import { sendChat } from "../lib/api";
import type { Citation, ChatMessage } from "../types/chat";

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Upload study materials, then ask a question or generate a practice exam grounded in those documents.",
      citations: [],
    },
  ]);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  async function ask(message: string, documentIds: string[]) {
    setError(null);
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      text: message,
      citations: [],
    };
    startTransition(() => setMessages((current) => [...current, userMessage]));

    try {
      const response = await sendChat(message, documentIds);
      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        text: response.answer,
        citations: response.citations,
      };
      startTransition(() => setMessages((current) => [...current, assistantMessage]));
      return response.citations;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to send message");
      return [] satisfies Citation[];
    }
  }

  return {
    ask,
    error,
    isPending,
    messages,
  };
}

