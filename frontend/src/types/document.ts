export type DocumentStatus = "uploading" | "processing" | "ready" | "failed" | "deleted";

export type DocumentRecord = {
  documentId: string;
  fileName: string;
  fileType: string;
  totalPages: number;
  ingestStatus: DocumentStatus;
  sourceUri: string;
  userId?: string | null;
  createdAt: string;
  updatedAt: string;
  errorMessage?: string | null;
};

export type UploadResult = {
  document: DocumentRecord;
  chunksIndexed: number;
};

