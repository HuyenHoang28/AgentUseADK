# API

Base URL: `http://localhost:8000`

Responses are wrapped as:

```json
{
  "data": {},
  "message": "ok"
}
```

Errors use:

```json
{
  "code": "400",
  "message": "Unsupported file type",
  "details": [],
  "requestId": null,
  "timestamp": "2026-06-24T00:00:00Z"
}
```

## GET `/api/health`

Returns backend status, environment, configured Gemini model, requested `agentMode`, active `activeAgentMode`, Google model configuration status, retrieval backend, local knowledge-base path, and whether managed retrieval config exists.

## POST `/api/documents/upload`

Multipart form fields:

- `file`: PDF, DOCX, PPTX, or TXT.
- `user_id`: optional.

Success: `201`

Returns the document metadata and number of chunks indexed.

Error cases:

- `400`: unsupported file type or empty file.
- `500`: upload or ingestion failure.

## GET `/api/documents`

Query:

- `user_id`: optional.

Returns uploaded documents excluding soft-deleted records.

## DELETE `/api/documents/{document_id}`

Soft-deletes a document and removes related chunks from the retrieval index boundary.

Error cases:

- `404`: document not found.

## POST `/api/chat`

Body:

```json
{
  "message": "Explain chapter 2",
  "sessionId": "default",
  "userId": null,
  "documentIds": [],
  "topK": 5
}
```

Returns:

- `answer`
- `citations`
- `sourceChunks`
- `usedRetrieval`
- `routedThroughAdk`

Academic questions should retrieve document chunks and cite them. If context is insufficient, the answer must be exactly `Kiến thức này không có trong tài liệu bạn cung cấp`.

## POST `/api/exams/generate`

Body:

```json
{
  "documentIds": [],
  "topic": "optional topic",
  "numMcq": 5,
  "numEssay": 5,
  "sessionId": "default",
  "userId": null
}
```

Returns:

- `sectionA`: multiple-choice questions.
- `sectionB`: essay questions.
- `sectionC`: detailed answer key.
- `citations`
- `markdown`
- `insufficientMaterial`

If the source material is insufficient, the API returns `insufficientMaterial: true` and does not invent questions.

## OpenAPI

FastAPI generates OpenAPI 3.1 at `/openapi.json`. Export locally:

```powershell
cd backend
python scripts/export_openapi.py > openapi.json
```

