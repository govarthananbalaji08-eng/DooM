import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.core.memory as memory_module
from app.core.agent import DoomAgent


class FakeLLM:
    def generate_title(self, message):
        return "Everyday Assistant Test"

    def generate(self, messages, task="general"):
        self.last_task = task
        return "# DOOM response\\n\\n- First point\\n- Second point"


class ConversationLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "doom-test.db"
        self.path_patcher = patch.object(memory_module, "DB_PATH", self.db_path)
        self.path_patcher.start()
        self.agent = DoomAgent()
        self.agent.llm = FakeLLM()

    def tearDown(self):
        self.path_patcher.stop()
        self.temp_dir.cleanup()

    def test_coding_message_passes_coding_task(self):
        self.agent.chat_with_session(
            "Write a Python script to rename files"
        )
        self.assertEqual(self.agent.llm.last_task, "coding")

    def test_everyday_message_passes_general_task(self):
        self.agent.chat_with_session("Help me plan my day")
        self.assertEqual(self.agent.llm.last_task, "general")

    def test_empty_database_has_no_conversations(self):
        self.assertEqual(self.agent.memory.list_sessions(), [])

    def test_first_message_creates_session_and_saves_messages(self):
        session_id, response = self.agent.chat_with_session(
            "Help me plan my day", None
        )

        self.assertTrue(session_id)
        self.assertIn("DOOM response", response)
        sessions = self.agent.memory.list_sessions()
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0][0], session_id)
        self.assertEqual(sessions[0][1], "Everyday Assistant Test")
        self.assertEqual(
            [item["role"] for item in self.agent.memory.get_history(session_id)],
            ["user", "assistant"],
        )

    def test_follow_up_uses_existing_session(self):
        session_id, _ = self.agent.chat_with_session("First message", None)
        returned_id, _ = self.agent.chat_with_session(
            "A follow-up question", session_id
        )

        self.assertEqual(returned_id, session_id)
        self.assertEqual(len(self.agent.memory.get_history(session_id)), 4)
        self.assertEqual(len(self.agent.memory.list_sessions()), 1)

    def test_blank_message_does_not_create_session(self):
        with self.assertRaises(ValueError):
            self.agent.chat_with_session("   ", None)
        self.assertEqual(self.agent.memory.list_sessions(), [])

    def test_unknown_session_is_rejected_without_creating_a_new_one(self):
        with self.assertRaises(ValueError):
            self.agent.chat_with_session("Continue this", "does-not-exist")
        self.assertEqual(self.agent.memory.list_sessions(), [])

    def test_empty_legacy_session_is_hidden_not_deleted(self):
        with self.agent.memory.connect() as conn:
            conn.execute(
                "INSERT INTO sessions (id, title) VALUES (?, ?)",
                ("legacy-empty", "Old empty draft"),
            )

        self.assertTrue(self.agent.memory.session_exists("legacy-empty"))
        self.assertEqual(self.agent.memory.list_sessions(), [])

    def test_deleting_session_removes_its_messages(self):
        session_id, _ = self.agent.chat_with_session("Create a test chat", None)
        self.assertTrue(self.agent.memory.delete_session(session_id))
        self.assertFalse(self.agent.memory.session_exists(session_id))
        self.assertEqual(self.agent.memory.list_sessions(), [])


if __name__ == "__main__":
    unittest.main()
