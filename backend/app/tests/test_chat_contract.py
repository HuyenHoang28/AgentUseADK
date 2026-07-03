from fastapi.testclient import TestClient

from app.agent.prompts import REFUSAL_MESSAGE
from app.agent.runner import get_agent_runtime
from app.main import app


def test_chat_greeting_does_not_require_retrieval():
    client = TestClient(app)
    response = client.post("/api/chat", json={"message": "hello"})
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["usedRetrieval"] is False
    assert payload["routedThroughAdk"] is False
    assert payload["citations"] == []


def test_chat_without_documents_asks_for_upload():
    client = TestClient(app)
    response = client.post(
        "/api/chat",
        json={"message": "Explain photosynthesis", "userId": "test-no-documents"},
    )
    assert response.status_code == 200
    payload = response.json()["data"]
    assert "upload documents first" in payload["answer"].lower()
    assert payload["routedThroughAdk"] is False


def test_refusal_message_contract():
    assert REFUSAL_MESSAGE == "Kiến thức này không có trong tài liệu bạn cung cấp"


def test_offline_chat_formats_grounded_answer_in_vietnamese():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
    }

    runtime.settings.agent_mode = "offline"
    runtime.settings.use_adk_runtime = False
    runtime.settings.allow_local_agent_fallback = True

    try:
        user_id = "chat-format-offline-user"
        upload = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_id},
            files={
                "file": (
                    "phan-tan.txt",
                    "Hệ phân tán là hệ thống gồm nhiều máy tính độc lập phối hợp với nhau thông qua mạng. Mục tiêu là chia sẻ tài nguyên, tăng độ tin cậy và khả năng mở rộng.".encode("utf-8"),
                    "text/plain",
                )
            },
        )
        assert upload.status_code == 201

        response = client.post(
            "/api/chat",
            headers={"X-User-Id": user_id},
            json={"message": "Hệ phân tán là gì và mục tiêu chính là gì?"},
        )
        assert response.status_code == 200
        payload = response.json()["data"]
        answer = payload["answer"]
        assert "Trả lời ngắn:" in answer
        assert "Ý chính:" in answer
        assert "Nguồn:" in answer
        assert "I found this" not in answer
        assert payload["citations"]
    finally:
        for key, value in previous.items():
            setattr(runtime.settings, key, value)


def test_offline_chat_uses_detailed_format_when_requested():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
    }

    runtime.settings.agent_mode = "offline"
    runtime.settings.use_adk_runtime = False
    runtime.settings.allow_local_agent_fallback = True

    try:
        user_id = "chat-detailed-offline-user"
        upload = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_id},
            files={
                "file": (
                    "mang.txt",
                    "Mạng máy tính kết nối các thiết bị để trao đổi dữ liệu. Việc kết nối giúp chia sẻ tài nguyên và tăng khả năng cộng tác.".encode("utf-8"),
                    "text/plain",
                )
            },
        )
        assert upload.status_code == 201

        response = client.post(
            "/api/chat",
            headers={"X-User-Id": user_id},
            json={"message": "Giải thích chi tiết mạng máy tính giúp ích gì?"},
        )
        assert response.status_code == 200
        answer = response.json()["data"]["answer"]
        assert "Trả lời ngắn:" in answer
        assert "Giải thích:" in answer
        assert "Nguồn:" in answer
    finally:
        for key, value in previous.items():
            setattr(runtime.settings, key, value)
def test_auto_mode_without_google_key_uses_local_knowledge_base():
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
    }

    runtime.settings.agent_mode = "auto"
    runtime.settings.use_adk_runtime = True
    runtime.settings.allow_local_agent_fallback = False
    runtime.settings.google_api_key = None
    runtime.settings.google_genai_use_vertexai = False
    runtime.settings.google_cloud_project = None
    runtime.settings.google_cloud_location = None

    try:
        user_id = "chat-auto-offline-user"
        upload = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_id},
            files={
                "file": (
                    "photosynthesis.txt",
                    b"Photosynthesis converts light energy into chemical energy stored in glucose.",
                    "text/plain",
                )
            },
        )
        assert upload.status_code == 201

        response = client.post(
            "/api/chat",
            headers={"X-User-Id": user_id},
            json={"message": "What does photosynthesis convert?"},
        )
        assert response.status_code == 200
        payload = response.json()["data"]
        assert payload["routedThroughAdk"] is False
        assert payload["usedRetrieval"] is True
        assert payload["citations"]
        assert "light energy" in payload["answer"].lower()
    finally:
        for key, value in previous.items():
            setattr(runtime.settings, key, value)


def test_online_mode_requires_google_model_configuration():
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
    }

    runtime.settings.agent_mode = "online"
    runtime.settings.use_adk_runtime = True
    runtime.settings.allow_local_agent_fallback = False
    runtime.settings.google_api_key = None
    runtime.settings.google_genai_use_vertexai = False
    runtime.settings.google_cloud_project = None
    runtime.settings.google_cloud_location = None

    try:
        user_id = "chat-online-no-google-user"
        upload = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_id},
            files={"file": ("biology.txt", b"Cells use mitochondria for ATP production.", "text/plain")},
        )
        assert upload.status_code == 201

        response = client.post(
            "/api/chat",
            headers={"X-User-Id": user_id},
            json={"message": "What do cells use mitochondria for?"},
        )
        assert response.status_code == 502
        assert "Online agent mode requires GOOGLE_API_KEY" in response.json()["message"]
    finally:
        for key, value in previous.items():
            setattr(runtime.settings, key, value)


def test_offline_chat_refuses_out_of_scope_question_with_weak_token_overlap():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous = {
        "agent_mode": runtime.settings.agent_mode,
        "use_adk_runtime": runtime.settings.use_adk_runtime,
        "allow_local_agent_fallback": runtime.settings.allow_local_agent_fallback,
    }

    runtime.settings.agent_mode = "offline"
    runtime.settings.use_adk_runtime = False
    runtime.settings.allow_local_agent_fallback = True

    try:
        user_id = "chat-out-of-scope-user"
        upload = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_id},
            files={
                "file": (
                    "phan-tich-thiet-ke.txt",
                    "Ca sử dụng mô tả tương tác giữa tác nhân và hệ thống. Thiết kế lớp tập trung vào trách nhiệm, thuộc tính và phương thức của lớp.".encode("utf-8"),
                    "text/plain",
                )
            },
        )
        assert upload.status_code == 201

        response = client.post(
            "/api/chat",
            headers={"X-User-Id": user_id},
            json={"message": "Messi sinh năm nào?"},
        )

        assert response.status_code == 200
        payload = response.json()["data"]
        assert payload["answer"] == REFUSAL_MESSAGE
        assert payload["citations"] == []
        assert payload["routedThroughAdk"] is False
        assert payload["usedRetrieval"] is True
    finally:
        for key, value in previous.items():
            setattr(runtime.settings, key, value)