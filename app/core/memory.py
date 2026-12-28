"""SQLite-backed conversation storage for DOOM.

A saved session is created only when the user sends the first message.
Unsent drafts live in the CLI/web client and are never written to SQLite.
"""

import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional


DB_PATH = Path(__file__).resolve().parents[2] / "database" / "doom.db"


class Memory:
    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.setup()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(DB_PATH, timeout=30)
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def setup(self) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id)
                        REFERENCES sessions(id)
                        ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id, id)"
            )

            # Migrate the legacy conversations table once, preserving its messages.
            old_table = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='conversations'"
            ).fetchone()
            if old_table:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)"
                )
                already_migrated = conn.execute(
                    "SELECT 1 FROM schema_migrations WHERE name='sessions_migration'"
                ).fetchone()
                if not already_migrated:
                    legacy_count = conn.execute(
                        "SELECT COUNT(*) FROM conversations"
                    ).fetchone()[0]
                    if legacy_count:
                        session_id = str(uuid.uuid4())
                        conn.execute(
                            "INSERT INTO sessions (id, title) VALUES (?, ?)",
                            (session_id, "Previous conversations"),
                        )
                        conn.execute(
                            """
                            INSERT INTO messages (session_id, role, content, timestamp)
                            SELECT ?, role, content, timestamp
                            FROM conversations
                            ORDER BY id
                            """,
                            (session_id,),
                        )
                    conn.execute(
                        "INSERT INTO schema_migrations (name) VALUES ('sessions_migration')"
                    )

    def create_session_with_first_message(
        self, content: str, title: str = "New conversation"
    ) -> str:
        """Create a session and its first user message in one transaction."""
        if not isinstance(content, str) or not content.strip():
            raise ValueError("The first conversation message cannot be empty.")

        session_id = str(uuid.uuid4())
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO sessions (id, title) VALUES (?, ?)",
                (session_id, title),
            )
            conn.execute(
                "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
                (session_id, content.strip()),
            )
        return session_id

    def session_exists(self, session_id: Optional[str]) -> bool:
        if not session_id:
            return False
        with self.connect() as conn:
            return conn.execute(
                "SELECT 1 FROM sessions WHERE id=?", (session_id,)
            ).fetchone() is not None

    def has_messages(self, session_id: str) -> bool:
        with self.connect() as conn:
            return conn.execute(
                "SELECT 1 FROM messages WHERE session_id=? LIMIT 1", (session_id,)
            ).fetchone() is not None

    def list_sessions(self):
        """Return conversations that contain at least one saved message.

        Legacy empty session rows are deliberately hidden rather than deleted,
        preserving old database contents while keeping the UI free of blanks.
        """
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT s.id, s.title, s.created_at, MAX(m.timestamp) AS last_message
                FROM sessions AS s
                JOIN messages AS m ON m.session_id = s.id
                GROUP BY s.id, s.title, s.created_at
                ORDER BY MAX(m.id) DESC
                """
            ).fetchall()

    def save(self, session_id: str, role: str, content: str) -> None:
        if not content:
            return
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content),
            )

    def update_session_title(self, session_id: str, title: str) -> bool:
        if not title or not title.strip():
            return False
        with self.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE sessions
                SET title=?
                WHERE id=? AND title='New conversation'
                """,
                (title.strip(), session_id),
            )
            return cursor.rowcount > 0

    def get_history(self, session_id: str, limit: int = 100):
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content
                FROM messages
                WHERE session_id=?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [{"role": role, "content": content} for role, content in reversed(rows)]

    def delete_session(self, session_id: str) -> bool:
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
            return cursor.rowcount > 0
