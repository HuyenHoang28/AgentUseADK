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
- Local knowledge base: filesystem storage and local chunk retrieval under `LOCAL_DATA_DIR`, used by both offline mode and online ADK tools.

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

Leave `VITE_API_BASE_URL` empty for local development; Vite proxies `/api` to `http://127.0.0.1:8000`. Open the frontend at `http://localhost:5173`. FastAPI serves OpenAPI at `http://localhost:8000/docs` and `http://localhost:8000/openapi.json`.

## ADK Agent

The ADK root agent is exported from `backend/app/agent/agent.py` and defined in `backend/app/agent/exam_agent.py`.

The Gemini model is configured from `GEMINI_MODEL`, defaulting to `gemini-2.5-pro`. The default temperature is configured by `TEMPERATURE=0.1`.

ADK tools are defined in `backend/app/agent/tools.py`:

- `query_knowledge_base`
- `generate_exam_from_sources`
- `list_documents`
- `get_document_sources`
- `delete_document`

Runtime flow is controlled by `AGENT_MODE`:

- `auto`: use online ADK/Gemini when Google model config exists, otherwise answer from the local knowledge base.
- `online`: require Google model config and route through ADK/Gemini.
- `offline`: never call Google; answer with deterministic local retrieval over uploaded documents.

Both online and offline flows use the local uploaded-document knowledge base in `LOCAL_DATA_DIR`. Online mode uses Gemini for reasoning while ADK tools retrieve local chunks; it does not need Google managed retrieval for laptop-local documents.

For Gemini Developer API, set `GOOGLE_API_KEY` and `GOOGLE_GENAI_USE_VERTEXAI=false`. For Vertex AI, set `GOOGLE_GENAI_USE_VERTEXAI=true` with `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`.

## Environment

Backend variables are documented in `backend/.env.example`. Required production values:

- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION`
- `AGENT_MODE=online`
- `GOOGLE_API_KEY` or `GOOGLE_GENAI_USE_VERTEXAI=true` with Application Default Credentials
- `GEMINI_MODEL`
- `GCS_BUCKET_NAME`
- `RAG_CORPUS_ID` or `VECTOR_INDEX_ID`
- `ALLOWED_ORIGINS`

Frontend:

- `VITE_API_BASE_URL`

## Deployment

Deploy the backend to Cloud Run or the Google Agent Platform runtime appropriate for your project. Deploy the frontend to Firebase Hosting, Vercel, or static Cloud Run hosting. See `docs/deployment.md`.

## Local Knowledge Base

Uploaded files are stored and chunked locally under `LOCAL_DATA_DIR` by default. This local knowledge base supports the offline flow directly and the online flow through ADK function tools. Managed Google retrieval can still be implemented later inside `RetrievalService`, but it is not required for laptop-local study documents.

  Port hiện đang listen:

  127.0.0.1:8000  backend
  127.0.0.1:5173  frontend

  Nếu lỗi này xuất hiện lại sau khi restart máy/terminal, chạy backend trước:

  cd backend
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

  rồi chạy frontend:

  cd frontend
  npm run dev -- --host 127.0.0.1