import os

from fastapi.testclient import TestClient

from app.config import Settings, configure_google_runtime_environment
from app.main import app


def test_health_check_returns_ok():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["status"] == "ok"
    assert "geminiModel" in payload["data"]
    assert payload["data"]["agentMode"] in {"auto", "online", "offline"}
    assert payload["data"]["activeAgentMode"] in {"online", "offline"}
    assert "googleModelConfigured" in payload["data"]
    assert payload["data"]["retrievalBackend"] in {"local-knowledge-base", "google-managed-retrieval"}
    assert "localKnowledgeBasePath" in payload["data"]
    assert payload["data"]["adkRuntimeEnabled"] is True
    assert payload["data"]["adkAgentLoaded"] is True


def test_google_runtime_environment_is_configured_from_settings(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "stale-key")
    settings = Settings(google_api_key="test-key")

    configure_google_runtime_environment(settings)

    assert settings.google_api_key == "test-key"
    assert os.environ["GOOGLE_API_KEY"] == "test-key"


def test_auto_agent_mode_uses_offline_without_google_config():
    settings = Settings(agent_mode="auto", google_api_key=None, google_genai_use_vertexai=False)

    assert settings.has_google_model_config is False
    assert settings.active_agent_mode == "offline"


def test_auto_agent_mode_uses_online_with_google_api_key():
    settings = Settings(agent_mode="auto", google_api_key="test-key")

    assert settings.has_google_model_config is True
    assert settings.active_agent_mode == "online"


def test_offline_agent_mode_does_not_export_google_runtime(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    settings = Settings(agent_mode="offline", google_api_key="test-key")

    configure_google_runtime_environment(settings)

    assert "GOOGLE_API_KEY" not in os.environ
