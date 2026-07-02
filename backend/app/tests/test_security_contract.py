from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile
from fastapi.testclient import TestClient

from app.agent.runner import get_agent_runtime
from app.agent.tools import ADK_TOOLS
from app.config import Settings
from app.main import app
from app.services.storage_service import StorageService


def test_upload_rejects_extension_spoofed_pdf():
    client = TestClient(app)

    response = client.post(
        "/api/documents/upload",
        headers={"X-User-Id": "security-upload-user"},
        files={"file": ("spoofed.pdf", b"not a real pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert "File content does not match .pdf" in response.json()["message"]



def test_office_upload_accepts_browser_octet_stream_mime():
    from docx import Document
    from pptx import Presentation

    client = TestClient(app)

    docx_buffer = BytesIO()
    document = Document()
    document.add_paragraph("Mitochondria produce ATP for cells.")
    document.save(docx_buffer)

    pptx_buffer = BytesIO()
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[0])
    slide.shapes.title.text = "Biology"
    slide.placeholders[1].text = "Photosynthesis converts light energy."
    deck.save(pptx_buffer)

    for file_name, contents in [
        ("biology.docx", docx_buffer.getvalue()),
        ("biology.pptx", pptx_buffer.getvalue()),
    ]:
        response = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": "security-octet-upload-user"},
            files={"file": (file_name, contents, "application/octet-stream")},
        )

        assert response.status_code == 201
        assert response.json()["data"]["document"]["ingestStatus"] == "ready"


def test_octet_stream_upload_still_rejects_spoofed_office_file():
    client = TestClient(app)

    response = client.post(
        "/api/documents/upload",
        headers={"X-User-Id": "security-octet-spoof-user"},
        files={"file": ("spoofed.docx", b"not a real docx", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "File content does not match .docx" in response.json()["message"]


def test_document_access_is_scoped_by_user_header():
    client = TestClient(app)
    runtime = get_agent_runtime()
    previous_use_adk = runtime.settings.use_adk_runtime
    previous_fallback = runtime.settings.allow_local_agent_fallback
    runtime.settings.use_adk_runtime = False
    runtime.settings.allow_local_agent_fallback = True

    try:
        user_a = "security-user-a"
        user_b = "security-user-b"
        upload_a = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_a},
            files={"file": ("alpha.txt", b"Alpha confidential mitochondria evidence", "text/plain")},
        )
        upload_b = client.post(
            "/api/documents/upload",
            headers={"X-User-Id": user_b},
            files={"file": ("beta.txt", b"Beta public algebra notes", "text/plain")},
        )
        assert upload_a.status_code == 201
        assert upload_b.status_code == 201
        document_a = upload_a.json()["data"]["document"]["documentId"]

        list_b = client.get("/api/documents", headers={"X-User-Id": user_b})
        listed_ids = {item["documentId"] for item in list_b.json()["data"]["documents"]}
        assert document_a not in listed_ids

        chat_b = client.post(
            "/api/chat",
            headers={"X-User-Id": user_b},
            json={"message": "What does Alpha say about mitochondria?"},
        )
        assert chat_b.status_code == 200
        assert chat_b.json()["data"]["citations"] == []

        delete_as_b = client.delete(f"/api/documents/{document_a}", headers={"X-User-Id": user_b})
        assert delete_as_b.status_code == 404

        list_a = client.get("/api/documents", headers={"X-User-Id": user_a})
        listed_a_ids = {item["documentId"] for item in list_a.json()["data"]["documents"]}
        assert document_a in listed_a_ids
    finally:
        runtime.settings.use_adk_runtime = previous_use_adk
        runtime.settings.allow_local_agent_fallback = previous_fallback


@pytest.mark.anyio
async def test_upload_size_limit_is_enforced_without_full_acceptance(tmp_path):
    settings = Settings(local_data_dir=str(tmp_path), max_upload_size_bytes=4)
    service = StorageService(settings)
    upload = UploadFile(filename="notes.txt", file=BytesIO(b"12345"))
    upload.headers = {"content-type": "text/plain"}

    with pytest.raises(ValueError, match="File too large"):
        await service.upload_file(upload, user_id="security-size-user")


def test_cors_rejects_wildcard_with_credentials():
    from app.security import validate_cors_origins

    with pytest.raises(ValueError, match="Wildcard CORS origins"):
        validate_cors_origins(["*"], allow_credentials=True)


def test_local_cors_allows_loopback_browser_origins():
    client = TestClient(app)

    for origin in ["http://127.0.0.1:5173", "http://localhost:5174"]:
        response = client.options(
            "/api/chat",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin


def test_production_errors_are_sanitized():
    from app.security import public_error_message

    settings = Settings(environment="production")
    assert public_error_message(RuntimeError("database password leaked"), settings) == "Internal server error"
    assert public_error_message(HTTPException(status_code=400, detail="Bad input"), settings) == "Bad input"


def test_adk_agent_has_no_web_search_tools():
    forbidden_names = {"web_search", "google_search", "search_web", "browser_search"}
    tool_names = {tool.__name__ for tool in ADK_TOOLS}

    assert forbidden_names.isdisjoint(tool_names)
