# Setup

## Google Cloud

1. Create or select a Google Cloud project.
2. Enable the APIs required by your chosen managed retrieval path:
   - Vertex AI API
   - Cloud Storage API
   - Gemini Enterprise Agent Platform / Agent Platform APIs available in your project
3. Configure Application Default Credentials locally:

```powershell
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

## Storage

Create a GCS bucket for original uploads:

```powershell
gcloud storage buckets create gs://YOUR_BUCKET_NAME --location=YOUR_LOCATION
```

Set `GCS_BUCKET_NAME` in `backend/.env`.

## Managed Retrieval

Choose one production retrieval backend:

- Vertex AI RAG Engine corpus
- Vertex AI Vector Search index
- Gemini Enterprise Agent Platform retrieval

Set one or more of:

- `RAG_CORPUS_ID`
- `VECTOR_INDEX_ID`

The current code isolates this behind `RetrievalService`; complete the concrete connector there for your selected Google Cloud resource.

## Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Runtime flow is controlled by:

```powershell
AGENT_MODE=auto
USE_ADK_RUNTIME=true
ALLOW_LOCAL_AGENT_FALLBACK=false
LOCAL_DATA_DIR=.local_data
```

Use these modes:

- `AGENT_MODE=auto`: online with Google when model config exists, otherwise local offline KB.
- `AGENT_MODE=online`: require Google model config and route through ADK/Gemini.
- `AGENT_MODE=offline`: never call Google; use uploaded chunks in `LOCAL_DATA_DIR` only.

Choose one Google authentication mode for `online` mode:

```powershell
# Gemini Developer API
GOOGLE_API_KEY=YOUR_API_KEY
GOOGLE_GENAI_USE_VERTEXAI=false
```

```powershell
# Vertex AI / Application Default Credentials
gcloud auth application-default login
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_CLOUD_LOCATION=YOUR_LOCATION
```

The online flow still retrieves source chunks from the local knowledge base by default. Upload files through the app; the backend stores originals and chunks under `LOCAL_DATA_DIR` on this laptop.

ADK CLI development:

```powershell
cd backend
adk run app/agent
adk web --port 8001
```

## Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Leave `VITE_API_BASE_URL` empty for local development so Vite proxies `/api` requests to `http://127.0.0.1:8000`. Set it only when the frontend is deployed separately from the backend.
