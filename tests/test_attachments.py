from fastapi.testclient import TestClient

INTERNAL_HEADERS = {"X-Internal-Api-Key": "test-internal-key-123"}


def test_summarize_attachment_with_text_preview(client: TestClient) -> None:
    res = client.post(
        "/api/v1/attachments/summarize",
        headers=INTERNAL_HEADERS,
        json={
            "filename": "design-notes.md",
            "mimeType": "text/markdown",
            "sizeBytes": 1240,
            "textPreview": "# Presence Spec\nLive status updates across rooms.",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "design-notes.md"
    assert body["category"] == "document"
    assert "Presence Spec" in body["summary"]
    assert "No executable" in body["safetyNote"]
    assert body["model"] == "fake-model"
    assert body["promptVersion"] == "v1"


def test_summarize_attachment_without_preview_categorizes_image(client: TestClient) -> None:
    res = client.post(
        "/api/v1/attachments/summarize",
        headers=INTERNAL_HEADERS,
        json={
            "filename": "wireframe.png",
            "mimeType": "image/png",
            "sizeBytes": 42000,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["category"] == "image"
    assert "wireframe.png" in body["summary"]
    assert "No executable" in body["safetyNote"]


def test_summarize_attachment_flags_dangerous_extension(client: TestClient) -> None:
    res = client.post(
        "/api/v1/attachments/summarize",
        headers=INTERNAL_HEADERS,
        json={
            "filename": "installer.exe",
            "mimeType": "application/octet-stream",
            "sizeBytes": 50000,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["category"] == "other"
    assert "executable or script" in body["safetyNote"].lower()


def test_summarize_attachment_validation_error_returns_422(client: TestClient) -> None:
    res = client.post(
        "/api/v1/attachments/summarize",
        headers=INTERNAL_HEADERS,
        json={
            "filename": "empty.txt",
            "mimeType": "text/plain",
            "sizeBytes": 0,
        },
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_summarize_attachment_missing_api_key_returns_401(client: TestClient) -> None:
    res = client.post(
        "/api/v1/attachments/summarize",
        json={
            "filename": "notes.txt",
            "mimeType": "text/plain",
            "sizeBytes": 100,
        },
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"
