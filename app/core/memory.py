
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "database" / "doom.db"


class Memory:

    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.setup()

    def setup(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def save(self, role, content):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO conversations (role, content) VALUES (?, ?)",
                (role, content)
            )

    def get_history(self, limit=20):
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute("""
                SELECT role, content
                FROM conversations
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [
            {"role": role, "content": content}
            for role, content in reversed(rows)
        ]

    def clear(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM conversations")
