# Architecture

## Flow

React Frontend -> FastAPI API Layer -> Google ADK Agent -> ADK Function Tools -> Storage / Retrieval Services -> Google managed retrieval -> Gemini through ADK -> cited response.

FastAPI exposes REST contracts and handles uploads. It does not directly call Gemini for final reasoning. The ADK agent is the orchestration layer.

## Knowledge Base

Uploaded documents are the single source of truth. The backend stores originals through `StorageService` and preserves chunk metadata:

- `document_id`
- `file_name`
- `file_type`
- `page_number`
- `chunk_id`
- `chunk_text`
- `source_uri`
- `user_id`
- `created_at`
- `ingest_status`

Local development persists this metadata under `.local_data`. Production should replace the metadata store with a managed database and wire `RetrievalService` to Vertex AI RAG Engine, Vertex AI Vector Search, or the Gemini Enterprise Agent Platform retrieval mechanism.

## Model

Gemini is configured inside the ADK agent from `GEMINI_MODEL`. The default is `gemini-2.5-pro`; temperature defaults to `0.1`. Model settings must stay environment-driven so projects can switch supported Gemini models without code changes.

## Agent

The ADK root agent is defined in `backend/app/agent/exam_agent.py` and exported through `backend/app/agent/agent.py`.

The system instruction enforces:

- greeting handling without retrieval,
- academic answers only from retrieved context,
- citations on grounded factual claims,
- exact refusal text when context is insufficient,
- no web search,
- no invented citations.

## Tools

The model can only reach external systems through ADK function tools:

- `query_knowledge_base`: retrieves uploaded document chunks only.
- `generate_exam_from_sources`: creates structured exams from retrieved chunks.
- `list_documents`: lists available uploads.
- `get_document_sources`: returns chunks for citation display.
- `delete_document`: soft-deletes metadata and removes indexed chunks.

No web search tool is configured.

## Services

Services are glue and infrastructure boundaries:

- `storage_service.py`: file validation, local/GCS upload, delete.
- `ingestion_service.py`: text extraction, page-aware chunking, indexing handoff.
- `retrieval_service.py`: managed retrieval boundary, with local-only fallback.
- `metadata_service.py`: local metadata persistence.
- `exam_service.py`: exam formatting and citation validation helpers.

Services do not replace ADK and do not orchestrate Gemini reasoning.

## Citation Flow

Ingestion preserves page metadata. Retrieval returns `RetrievedChunk` objects with file name, page number, chunk ID, URI, and score. Agent/tool responses include citations derived from those chunks. The frontend renders citation badges and source excerpts.

## Conversational Handling

Simple greetings, thanks, acknowledgements, and goodbyes can be answered directly. Academic, exam, explanation, definition, comparison, summarization, and document questions must use retrieval.

