# EXAM AGENT

EXAM AGENT is a closed-loop AI study assistant grounded in user-uploaded learning materials. The app is built as an ADK-first system: React calls FastAPI, FastAPI routes AI workflows to the Google ADK agent, and the agent uses function tools for retrieval, citation lookup, document listing, exam generation, and deletion.

## Core Features

- Upload PDF, DOCX, PPTX, and TXT files.
- Preserve document, page, chunk, and source URI metadata for citations.
- Ask document-grounded questions through `/api/chat`.
- Generate practice exams through `/api/exams/generate`.
- Return the exact refusal message when retrieved documents do not contain an answer: `Kiến thức này không có trong tài liệu bạn cung cấp`.
- Allow simple greetings and acknowledgements without retrieval.
- Keep web search out of the agent toolset.

## Tech Stack

- Backend: FastAPI, Pydantic v2, Google ADK, optional Google Cloud Storage, managed retrieval boundary for Vertex AI RAG Engine / Vector Search / Agent Platform retrieval.
- Frontend: React, Vite, TypeScript, Tailwind CSS v4, shadcn-style local primitives, lucide-react.
- Local development: filesystem storage and a local keyword retriever for upload/API testing only.

## Local Setup

Backend:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Frontend:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the frontend at `http://localhost:5173`. FastAPI serves OpenAPI at `http://localhost:8000/docs` and `http://localhost:8000/openapi.json`.

## ADK Agent

The ADK root agent is exported from `backend/app/agent/agent.py` and defined in `backend/app/agent/exam_agent.py`.

The Gemini model is configured from `GEMINI_MODEL`, defaulting to `gemini-2.5-pro`. The default temperature is configured by `TEMPERATURE=0.1`.

ADK tools are defined in `backend/app/agent/tools.py`:

- `query_knowledge_base`
- `generate_exam_from_sources`
- `list_documents`
- `get_document_sources`
- `delete_document`

For live ADK execution through the FastAPI runner, set `USE_ADK_RUNTIME=true` and configure Google authentication. Without that flag, the API uses a local deterministic fallback while preserving the same service boundaries.

## Environment

Backend variables are documented in `backend/.env.example`. Required production values:

- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION`
- `GEMINI_MODEL`
- `GCS_BUCKET_NAME`
- `RAG_CORPUS_ID` or `VECTOR_INDEX_ID`
- `ALLOWED_ORIGINS`

Frontend:

- `VITE_API_BASE_URL`

## Deployment

Deploy the backend to Cloud Run or the Google Agent Platform runtime appropriate for your project. Deploy the frontend to Firebase Hosting, Vercel, or static Cloud Run hosting. See `docs/deployment.md`.

## Current Local Limitation

The local retriever is a development-only keyword fallback so the project runs before Google Cloud resources exist. Production retrieval should be completed inside `RetrievalService` with Vertex AI RAG Engine, Vertex AI Vector Search, or Gemini Enterprise Agent Platform retrieval.

