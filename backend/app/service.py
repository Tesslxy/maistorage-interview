from __future__ import annotations

from collections.abc import AsyncIterator
import json
import logging
from typing import Protocol

from .database import MessageRepository

logger = logging.getLogger(__name__)


class StreamingLLM(Protocol):
    def stream_chat(self, messages: list[dict[str, str]]) -> AsyncIterator[str]: ...


def sse_event(event_type: str, **payload: str) -> str:
    return f"data: {json.dumps({'type': event_type, **payload})}\n\n"


class ChatService:
    def __init__(self, repository: MessageRepository, llm: StreamingLLM, history_limit: int = 20):
        self.repository = repository
        self.llm = llm
        self.history_limit = history_limit

    async def stream_response(self, session_id: str, user_message: str) -> AsyncIterator[str]:
        history = self.repository.get_history(session_id, self.history_limit)
        messages = [*history, {"role": "user", "content": user_message}]
        answer_parts: list[str] = []

        try:
            async for token in self.llm.stream_chat(messages):
                answer_parts.append(token)
                yield sse_event("token", content=token)

            answer = "".join(answer_parts)
            if not answer:
                raise RuntimeError("The model returned an empty response.")
            self.repository.save_exchange(session_id, user_message, answer)
            yield sse_event("done")
        except Exception as exc:
            logger.exception("Chat generation failed")
            yield sse_event(
                "error",
                message=(
                    "Could not reach the local model. Confirm Ollama is running and the "
                    "configured model has been downloaded."
                    if isinstance(exc, httpx_error_types())
                    else str(exc)
                ),
            )


def httpx_error_types() -> tuple[type[Exception], ...]:
    # Import lazily so the service remains straightforward to fake in unit tests.
    import httpx

    return (httpx.HTTPError,)

