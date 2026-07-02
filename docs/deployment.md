# Deployment

## Backend: Cloud Run

1. Configure production environment variables:
   - `GOOGLE_CLOUD_PROJECT`
   - `GOOGLE_CLOUD_LOCATION`
   - `GEMINI_MODEL`
   - `AGENT_MODE=online`
   - `GCS_BUCKET_NAME`
   - `RAG_CORPUS_ID` or `VECTOR_INDEX_ID`
   - `ALLOWED_ORIGINS`
   - `ENVIRONMENT=production`
   - `DEV_MOCK_RETRIEVER=false`
   - `USE_ADK_RUNTIME=true`
2. Grant the runtime service account access to:
   - GCS bucket objects
   - Vertex AI / Agent Platform resources
   - retrieval corpus or vector index
3. Build and deploy with Cloud Run using your preferred CI/CD pipeline.

Example command shape:

```powershell
gcloud run deploy exam-agent-api `
  --source backend `
  --region YOUR_REGION `
  --allow-unauthenticated `
  --set-env-vars ENVIRONMENT=production,USE_ADK_RUNTIME=true
```

## Backend: Agent Platform Runtime

The ADK agent export lives at `backend/app/agent/agent.py`. Use the deployment path recommended by Google Agent Platform for your project and point the runtime at the backend agent package. Keep FastAPI as the product API layer when serving the custom frontend.

## Frontend

Build:

```powershell
cd frontend
npm install
npm run build
```

Deploy the `frontend/dist` output to Firebase Hosting, Vercel, or static Cloud Run hosting.

Set:

- `VITE_API_BASE_URL=https://YOUR_BACKEND_URL`

## Post-Deployment Checks

1. `GET /api/health` returns `status=ok`.
2. Frontend can list documents.
3. Upload stores originals in GCS.
4. Retrieval hits the selected knowledge-base backend (`local-knowledge-base` or a configured managed retrieval connector).
5. `/api/chat` routes through the ADK agent.
6. `/api/exams/generate` routes through the ADK agent.
7. Academic answers include citations.
8. No web search tool is present.

