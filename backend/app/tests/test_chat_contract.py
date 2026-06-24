from fastapi.testclient import TestClient

from app.agent.prompts import REFUSAL_MESSAGE
from app.main import app


def test_chat_greeting_does_not_require_retrieval():
    client = TestClient(app)
    response = client.post("/api/chat", json={"message": "hello"})
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["usedRetrieval"] is False
    assert payload["citations"] == []


def test_chat_without_documents_asks_for_upload():
    client = TestClient(app)
    response = client.post("/api/chat", json={"message": "Explain photosynthesis"})
    assert response.status_code == 200
    payload = response.json()["data"]
    assert "upload documents first" in payload["answer"].lower()


def test_refusal_message_contract():
    assert REFUSAL_MESSAGE == "Kiến thức này không có trong tài liệu bạn cung cấp"

