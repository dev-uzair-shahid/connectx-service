import pytest
from fastapi.testclient import TestClient

API_HEADERS = {"X-Internal-Api-Key": "test-internal-key-123"}


def test_chat_suggest_requires_internal_api_key(client: TestClient) -> None:
    res = client.post(
        "/api/v1/chat/suggest",
        json={
            "roomId": "general",
            "messages": [{"sender": "Alice", "text": "Can we deploy today?"}],
        },
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"


def test_chat_suggest_empty_messages_returns_422(client: TestClient) -> None:
    res = client.post(
        "/api/v1/chat/suggest",
        headers=API_HEADERS,
        json={"roomId": "general", "messages": []},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("tone", "expected_marker"),
    [
        ("concise", "On it"),
        ("friendly", "Hey Alice!"),
        ("professional", "Thank you for the update"),
    ],
)
def test_chat_suggest_returns_tone_aware_suggestions(
    client: TestClient,
    tone: str,
    expected_marker: str,
) -> None:
    res = client.post(
        "/api/v1/chat/suggest",
        headers=API_HEADERS,
        json={
            "roomId": "engineering",
            "tone": tone,
            "messages": [
                {"sender": "Bob", "text": "Build finished on staging."},
                {"sender": "Alice", "text": "Can we verify the WebSocket latency?"},
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["suggestions"]) == 3
    assert all(isinstance(item, str) and len(item) > 0 for item in body["suggestions"])
    assert expected_marker in body["suggestions"][0]
    assert "engineering" in body["summary"]
    assert "Alice" in body["summary"]
    assert body["model"] == "fake-model"
    assert body["promptVersion"] == "chat_suggest@v1"
