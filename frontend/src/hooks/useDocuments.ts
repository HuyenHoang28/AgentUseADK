import { useCallback, useEffect, useState, useTransition } from "react";

import { deleteDocument, listDocuments, uploadDocument } from "../lib/api";
import type { DocumentRecord } from "../types/document";

export function useDocuments() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isPending, startTransition] = useTransition();

  const refresh = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const nextDocuments = await listDocuments();
      startTransition(() => setDocuments(nextDocuments));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load documents");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const upload = useCallback(
    async (file: File) => {
      setError(null);
      const result = await uploadDocument(file);
      await refresh();
      return result;
    },
    [refresh],
  );

  const remove = useCallback(
    async (documentId: string) => {
      setError(null);
      await deleteDocument(documentId);
      await refresh();
    },
    [refresh],
  );

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return {
    documents,
    error,
    isLoading: isLoading || isPending,
    refresh,
    remove,
    upload,
  };
}

