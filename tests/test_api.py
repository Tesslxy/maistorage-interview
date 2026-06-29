import json

from fastapi.testclient import TestClient

from app.main import create_app
from conftest import FakeLLM


def parse_events(response) -> list[dict]:
    return [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def test_endpoint_streams_tokens_and_done(settings):
    app = create_app(settings, FakeLLM(["stream", "ing"]))

    with TestClient(app) as client:
        response = client.post(
            "/api/chat", json={"session_id": "default", "message": "Hello"}
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert parse_events(response) == [
        {"type": "token", "content": "stream"},
        {"type": "token", "content": "ing"},
        {"type": "done"},
    ]


def test_second_question_receives_previous_exchange(settings):
    llm = FakeLLM(["answer"])
    app = create_app(settings, llm)

    with TestClient(app) as client:
        client.post("/api/chat", json={"session_id": "default", "message": "First"})
        client.post("/api/chat", json={"session_id": "default", "message": "Second"})

    assert llm.calls[1] == [
        {"role": "user", "content": "First"},
        {"role": "assistant", "content": "answer"},
        {"role": "user", "content": "Second"},
    ]


def test_blank_message_is_rejected_before_streaming(settings):
    app = create_app(settings, FakeLLM())

    with TestClient(app) as client:
        response = client.post(
            "/api/chat", json={"session_id": "default", "message": "   "}
        )

    assert response.status_code == 422
