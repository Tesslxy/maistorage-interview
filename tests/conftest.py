from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import replace
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))

from app.config import Settings


class FakeLLM:
    def __init__(self, tokens: list[str] | None = None, error: Exception | None = None):
        self.tokens = tokens or ["Hello", " there"]
        self.error = error
        self.calls: list[list[dict[str, str]]] = []

    async def stream_chat(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        self.calls.append(messages)
        if self.error:
            raise self.error
        for token in self.tokens:
            yield token


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return replace(Settings(), database_path=str(tmp_path / "chat.db"))
