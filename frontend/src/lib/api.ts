import type { ChatResponse } from "../types/chat";
import type { DocumentRecord, UploadResult } from "../types/document";
import type { AdaptiveQuizAttempt, AdaptiveQuizResponse, ExamExportFormat, ExamResponse, FlashcardSetResponse } from "../types/exam";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL?.trim() ?? "").replace(/\/$/, "");

type ApiEnvelope<T> = {
  data: T;
  message: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: init?.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
      ...init,
    });
  } catch (err) {
    throw new Error("Unable to reach the API server. Make sure the backend is running on port 8000.");
  }

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(payload?.message ?? payload?.detail ?? "Request failed");
  }
  return (payload as ApiEnvelope<T>).data;
}

async function requestBlob(path: string, init?: RequestInit): Promise<Blob> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch (err) {
    throw new Error("Unable to reach the API server. Make sure the backend is running on port 8000.");
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(payload?.message ?? payload?.detail ?? "Request failed");
  }
  return response.blob();
}

export async function listDocuments() {
  const payload = await request<{ documents: DocumentRecord[] }>("/api/documents");
  return payload.documents;
}

export async function uploadDocument(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  return request<UploadResult>("/api/documents/upload", {
    method: "POST",
    body: formData,
  });
}

export async function deleteDocument(documentId: string) {
  return request<{ documentId: string; status: string }>(`/api/documents/${documentId}`, {
    method: "DELETE",
  });
}

export async function sendChat(message: string, documentIds: string[]) {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message, documentIds }),
  });
}

export async function generateExam(input: {
  documentIds: string[];
  topic?: string;
  numMcq: number;
  numEssay: number;
}) {
  return request<ExamResponse>("/api/exams/generate", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function generateFlashcards(input: {
  documentIds: string[];
  topic?: string;
  count: number;
}) {
  return request<FlashcardSetResponse>("/api/exams/flashcards", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function generateAdaptiveQuiz(input: {
  documentIds: string[];
  topic?: string;
  count: number;
  incorrectChunkIds?: string[];
  previousAttempts?: AdaptiveQuizAttempt[];
}) {
  return request<AdaptiveQuizResponse>("/api/exams/adaptive", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function exportExamFile(input: {
  exam: ExamResponse;
  format: ExamExportFormat;
  includeAnswers: boolean;
  includeCitations: boolean;
}) {
  return requestBlob("/api/exams/export", {
    method: "POST",
    body: JSON.stringify(input),
  });
}