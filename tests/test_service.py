import json

import pytest

from app.database import MessageRepository
from app.service import ChatService
from conftest import FakeLLM


def event_payload(event: str) -> dict:
    return json.loads(event.removeprefix("data: ").strip())


@pytest.mark.asyncio
async def test_tokens_are_streamed_and_exchange_is_saved(tmp_path):
    repository = MessageRepository(str(tmp_path / "chat.db"))
    repository.initialize()
    service = ChatService(repository, FakeLLM(["A", "B"]))

    events = [event async for event in service.stream_response("default", "Question")]

    assert [event_payload(event) for event in events] == [
        {"type": "token", "content": "A"},
        {"type": "token", "content": "B"},
        {"type": "done"},
    ]
    assert repository.get_history("default")[-1]["content"] == "AB"


@pytest.mark.asyncio
async def test_failure_emits_error_without_saving_partial_exchange(tmp_path):
    repository = MessageRepository(str(tmp_path / "chat.db"))
    repository.initialize()
    service = ChatService(repository, FakeLLM(error=RuntimeError("model failed")))

    events = [event async for event in service.stream_response("default", "Question")]

    assert event_payload(events[-1]) == {"type": "error", "message": "model failed"}
    assert repository.get_history("default") == []
