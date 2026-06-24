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

Optional live ADK runtime:

```powershell
$env:USE_ADK_RUNTIME="true"
uvicorn app.main:app --reload
```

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

