from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from .config import Settings
from .database import MessageRepository
from .ollama import OllamaClient
from .service import ChatService, StreamingLLM


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be blank")
        return value


def create_app(settings: Settings | None = None, llm_client: StreamingLLM | None = None) -> FastAPI:
    settings = settings or Settings()
    repository = MessageRepository(settings.database_path)
    repository.initialize()
    llm = llm_client or OllamaClient(
        settings.ollama_base_url,
        settings.ollama_model,
        settings.request_timeout_seconds,
    )
    service = ChatService(repository, llm, settings.history_limit)

    app = FastAPI(
        title="Local LLM Streaming Chat API",
        description="A single streaming endpoint with SQLite conversation memory.",
        version="1.0.0",
    )
    app.state.repository = repository
    app.state.chat_service = service

    @app.post("/api/chat", response_class=StreamingResponse)
    async def chat(request: ChatRequest) -> StreamingResponse:
        return StreamingResponse(
            service.stream_response(request.session_id, request.message),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    return app


app = create_app()
