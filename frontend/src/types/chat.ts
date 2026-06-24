export type Citation = {
  documentId: string;
  fileName: string;
  pageNumber: number;
  chunkId: string;
  sourceUri?: string | null;
  excerpt: string;
  score?: number | null;
};

export type ChatResponse = {
  answer: string;
  citations: Citation[];
  sourceChunks: string[];
  sessionId: string;
  routedThroughAdk: boolean;
  usedRetrieval: boolean;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations: Citation[];
};

