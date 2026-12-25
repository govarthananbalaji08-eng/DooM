
import sqlite3
import uuid
from pathlib import Path

DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "database"
    / "doom.db"
)


class Memory:

    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.setup()

    def connect(self):
        return sqlite3.connect(DB_PATH)

    def setup(self):
        with self.connect() as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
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
            """)

            # Preserve conversations from the previous database.
            old_table = conn.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name='conversations'
            """).fetchone()

            if old_table:

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        name TEXT PRIMARY KEY
                    )
                """)

                already_migrated = conn.execute("""
                    SELECT 1 FROM schema_migrations
                    WHERE name='sessions_migration'
                """).fetchone()

                if not already_migrated:
                    session_id = str(uuid.uuid4())

                    conn.execute("""
                        INSERT INTO sessions (id, title)
                        VALUES (?, ?)
                    """, (session_id, "Previous conversations"))

                    conn.execute("""
                        INSERT INTO messages
                        (session_id, role, content, timestamp)
                        SELECT ?, role, content, timestamp
                        FROM conversations
                        ORDER BY id
                    """, (session_id,))

                    conn.execute("""
                        INSERT INTO schema_migrations (name)
                        VALUES ('sessions_migration')
                    """)

    def create_session(self, title="New conversation"):
        session_id = str(uuid.uuid4())

        with self.connect() as conn:
            conn.execute("""
                INSERT INTO sessions (id, title)
                VALUES (?, ?)
            """, (session_id, title))

        return session_id

    def list_sessions(self):
        with self.connect() as conn:
            return conn.execute("""
                SELECT s.id, s.title, s.created_at,
                       MAX(m.timestamp) AS last_message
                FROM sessions s
                LEFT JOIN messages m ON s.id = m.session_id
                GROUP BY s.id
                ORDER BY COALESCE(last_message, s.created_at) DESC
            """).fetchall()

    def save(self, session_id, role, content):
        with self.connect() as conn:
            conn.execute("""
                INSERT INTO messages (session_id, role, content)
                VALUES (?, ?, ?)
            """, (session_id, role, content))

            if role == "user":
                session = conn.execute("""
                    SELECT title FROM sessions WHERE id=?
                """, (session_id,)).fetchone()

                if session and session[0] == "New conversation":
                    title = content.strip().replace("\n", " ")[:45]
                    conn.execute("""
                        UPDATE sessions SET title=? WHERE id=?
                    """, (title or "New conversation", session_id))

    def get_history(self, session_id, limit=50):
        with self.connect() as conn:
            rows = conn.execute("""
                SELECT role, content
                FROM messages
                WHERE session_id=?
                ORDER BY id DESC
                LIMIT ?
            """, (session_id, limit)).fetchall()

        return [
            {"role": role, "content": content}
            for role, content in reversed(rows)
        ]

    def delete_session(self, session_id):
        with self.connect() as conn:
            conn.execute("PRAGMA foreign_keys=ON")

            cursor = conn.execute("""
                DELETE FROM sessions WHERE id=?
            """, (session_id,))

            return cursor.rowcount > 0
