from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Iterable


class MessageRepository:
    """Small SQLite repository; each operation owns its connection."""

    def __init__(self, database_path: str):
        self.database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_session_id_id "
                "ON messages(session_id, id)"
            )

    def get_history(self, session_id: str, limit: int = 20) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT role, content
                FROM (
                    SELECT id, role, content
                    FROM messages
                    WHERE session_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                )
                ORDER BY id ASC
                """,
                (session_id, limit),
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def save_exchange(self, session_id: str, user_message: str, assistant_message: str) -> None:
        rows: Iterable[tuple[str, str, str]] = (
            (session_id, "user", user_message),
            (session_id, "assistant", assistant_message),
        )
        with self._connect() as connection:
            connection.executemany(
                "INSERT INTO messages(session_id, role, content) VALUES (?, ?, ?)", rows
            )

