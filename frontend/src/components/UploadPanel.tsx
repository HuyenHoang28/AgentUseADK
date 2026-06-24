import { FileUpIcon, Loader2Icon } from "lucide-react";
import { useRef, useState } from "react";

import { Button } from "./ui/button";
import { FieldDescription } from "./ui/field";

type UploadPanelProps = {
  onUpload: (file: File) => Promise<unknown>;
};

const ACCEPTED_TYPES = ".pdf,.docx,.pptx,.txt";

export function UploadPanel({ onUpload }: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [status, setStatus] = useState<string>("Ready for PDF, DOCX, PPTX, or TXT");

  async function handleFiles(fileList: FileList | null) {
    const file = fileList?.[0];
    if (!file) return;
    setIsUploading(true);
    setStatus(`Processing ${file.name}`);
    try {
      await onUpload(file);
      setStatus(`${file.name} is ready`);
    } catch (err) {
      setStatus(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setIsUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  return (
    <div
      className={[
        "flex min-h-44 flex-col items-center justify-center gap-4 rounded-lg border border-dashed p-5 text-center transition-colors",
        isDragging ? "border-primary bg-secondary" : "border-border bg-muted/45",
      ].join(" ")}
      onDragEnter={(event) => {
        event.preventDefault();
        setIsDragging(true);
      }}
      onDragOver={(event) => event.preventDefault()}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setIsDragging(false);
        void handleFiles(event.dataTransfer.files);
      }}
    >
      <div className="flex size-12 items-center justify-center rounded-md border border-border bg-card">
        {isUploading ? <Loader2Icon className="size-5 animate-spin" /> : <FileUpIcon className="size-5" />}
      </div>
      <div className="flex flex-col gap-1">
        <p className="font-display text-lg font-semibold">Drop learning material</p>
        <FieldDescription>{status}</FieldDescription>
      </div>
      <input
        ref={inputRef}
        className="sr-only"
        type="file"
        accept={ACCEPTED_TYPES}
        onChange={(event) => void handleFiles(event.target.files)}
      />
      <Button type="button" onClick={() => inputRef.current?.click()} disabled={isUploading}>
        <FileUpIcon data-icon="inline-start" />
        Upload
      </Button>
    </div>
  );
}

