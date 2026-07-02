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