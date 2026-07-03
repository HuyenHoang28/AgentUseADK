from fastapi.testclient import TestClient

from app.agent.runner import AdkRuntimeUnavailable, get_agent_runtime
from app.main import app


def _upload_text(client: TestClient, user_id: str, file_name: str, body: str):
    return client.post(
        "/api/documents/upload",
        headers={"X-User-Id": user_id},
        files={"file": (file_name, body.encode("utf-8"), "text/plain")},
    )


def test_generate_exam_falls_back_to_local_when_adk_is_rate_limited(monkeypatch):
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
        "google_api_key": runtime.settings.google_api_key,
        "google_genai_use_vertexai": runtime.settings.google_genai_use_vertexai,
        "google_cloud_project": runtime.settings.google_cloud_project,
        "google_cloud_location": runtime.settings.google_cloud_location,
        "adk_quota_blocked_until": runtime._adk_quota_blocked_until,
    }

    runtime.settings.agent_mode = "online"
    runtime.settings.use_adk_runtime = True
    runtime.settings.allow_local_agent_fallback = False
    runtime.settings.google_api_key = "test-key"
    runtime.settings.google_genai_use_vertexai = False
    runtime.settings.google_cloud_project = None
    runtime.settings.google_cloud_location = None
    runtime._adk_quota_blocked_until = 0.0

    async def rate_limited_adk(*_args, **_kwargs):
        raise AdkRuntimeUnavailable(
            "ADK runtime failed: 429 RESOURCE_EXHAUSTED. "
            "Quota exceeded for metric: generate_content_free_tier_requests. "
            "Please retry in 25.031s."
        )

    monkeypatch.setattr(runtime, "_should_use_live_adk", lambda: True)
    monkeypatch.setattr(runtime, "_run_adk", rate_limited_adk)

    try:
        user_id = "exam-rate-limit-fallback-user"
        upload_a = _upload_text(
            client,
            user_id,
            "distributed-systems-a.txt",
            "Distributed systems coordinate independent computers over a network to share resources.",
        )
        upload_b = _upload_text(
            client,
            user_id,
            "distributed-systems-b.txt",
            "Replication improves reliability because copies of data remain available after failures.",
        )
        assert upload_a.status_code == 201
        assert upload_b.status_code == 201

        response = client.post(
            "/api/exams/generate",
            headers={"X-User-Id": user_id},
            json={"numMcq": 1, "numEssay": 1},
        )

        assert response.status_code == 200
        payload = response.json()["data"]
        assert payload["routedThroughAdk"] is False
        assert payload["insufficientMaterial"] is False
        assert len(payload["sectionA"]) == 1
        assert len(payload["sectionB"]) == 1
        assert payload["citations"]
        assert runtime._is_adk_quota_blocked() is True
    finally:
        runtime._adk_quota_blocked_until = previous.pop("adk_quota_blocked_until")
        for key, value in previous.items():
            setattr(runtime.settings, key, value)


def test_generate_exam_keeps_non_quota_adk_errors_visible(monkeypatch):
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
        "google_api_key": runtime.settings.google_api_key,
        "google_genai_use_vertexai": runtime.settings.google_genai_use_vertexai,
        "google_cloud_project": runtime.settings.google_cloud_project,
        "google_cloud_location": runtime.settings.google_cloud_location,
        "adk_quota_blocked_until": runtime._adk_quota_blocked_until,
    }

    runtime.settings.agent_mode = "online"
    runtime.settings.use_adk_runtime = True
    runtime.settings.allow_local_agent_fallback = False
    runtime.settings.google_api_key = "test-key"
    runtime.settings.google_genai_use_vertexai = False
    runtime.settings.google_cloud_project = None
    runtime.settings.google_cloud_location = None
    runtime._adk_quota_blocked_until = 0.0

    async def failing_adk(*_args, **_kwargs):
        raise AdkRuntimeUnavailable("ADK runtime failed: invalid API key")

    monkeypatch.setattr(runtime, "_should_use_live_adk", lambda: True)
    monkeypatch.setattr(runtime, "_run_adk", failing_adk)

    try:
        response = client.post(
            "/api/exams/generate",
            headers={"X-User-Id": "exam-non-quota-error-user"},
            json={"numMcq": 1, "numEssay": 1},
        )

        assert response.status_code == 502
        assert "invalid API key" in response.json()["message"]
    finally:
        runtime._adk_quota_blocked_until = previous.pop("adk_quota_blocked_until")
        for key, value in previous.items():
            setattr(runtime.settings, key, value)

def _set_offline_runtime(runtime):
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
        "adk_quota_blocked_until": runtime._adk_quota_blocked_until,
    }
    runtime.settings.agent_mode = "offline"
    runtime.settings.use_adk_runtime = False
    runtime.settings.allow_local_agent_fallback = True
    runtime._adk_quota_blocked_until = 0.0
    return previous


def _restore_runtime(runtime, previous):
    runtime._adk_quota_blocked_until = previous.pop("adk_quota_blocked_until")
    for key, value in previous.items():
        setattr(runtime.settings, key, value)


def test_generate_flashcards_returns_cited_cards():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = _set_offline_runtime(runtime)

    try:
        user_id = "flashcards-contract-user"
        assert _upload_text(client, user_id, "networks-a.txt", "Routers forward packets between computer networks.").status_code == 201
        assert _upload_text(client, user_id, "networks-b.txt", "Switches connect devices within the same local network.").status_code == 201

        response = client.post(
            "/api/exams/flashcards",
            headers={"X-User-Id": user_id},
            json={"count": 2},
        )

        assert response.status_code == 200
        payload = response.json()["data"]
        assert payload["routedThroughAdk"] is False
        assert payload["insufficientMaterial"] is False
        assert len(payload["flashcards"]) == 2
        assert payload["flashcards"][0]["citations"]
    finally:
        _restore_runtime(runtime, previous)


def test_generate_adaptive_quiz_prioritizes_incorrect_chunks():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = _set_offline_runtime(runtime)

    try:
        user_id = "adaptive-contract-user"
        assert _upload_text(client, user_id, "os-a.txt", "A process is a running program with its own address space.").status_code == 201
        assert _upload_text(client, user_id, "os-b.txt", "A thread is a lightweight unit of execution inside a process.").status_code == 201

        cards = client.post(
            "/api/exams/flashcards",
            headers={"X-User-Id": user_id},
            json={"count": 2},
        ).json()["data"]["flashcards"]
        missed_chunk = cards[1]["citations"][0]["chunkId"]

        response = client.post(
            "/api/exams/adaptive",
            headers={"X-User-Id": user_id},
            json={"count": 2, "incorrectChunkIds": [missed_chunk]},
        )

        assert response.status_code == 200
        payload = response.json()["data"]
        assert payload["routedThroughAdk"] is False
        assert payload["focus"] == "weak_sources"
        assert len(payload["questions"]) == 2
        assert payload["questions"][0]["citations"][0]["chunkId"] == missed_chunk
    finally:
        _restore_runtime(runtime, previous)


def test_export_exam_supports_student_markdown_and_docx():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = _set_offline_runtime(runtime)

    try:
        user_id = "export-contract-user"
        assert _upload_text(client, user_id, "db-a.txt", "A primary key uniquely identifies each record in a table.").status_code == 201
        assert _upload_text(client, user_id, "db-b.txt", "A foreign key links records between related tables.").status_code == 201

        exam_response = client.post(
            "/api/exams/generate",
            headers={"X-User-Id": user_id},
            json={"numMcq": 1, "numEssay": 1},
        )
        assert exam_response.status_code == 200
        exam = exam_response.json()["data"]

        markdown = client.post(
            "/api/exams/export",
            json={"exam": exam, "format": "markdown", "includeAnswers": False, "includeCitations": False},
        )
        assert markdown.status_code == 200
        assert "Section C" not in markdown.text
        assert "Citations:" not in markdown.text

        docx = client.post(
            "/api/exams/export",
            json={"exam": exam, "format": "docx", "includeAnswers": True, "includeCitations": True},
        )
        assert docx.status_code == 200
        assert docx.headers["content-type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        assert docx.content.startswith(b"PK")
    finally:
        _restore_runtime(runtime, previous)
