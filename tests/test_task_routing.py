import unittest

from app.core.agent import DoomAgent


class TaskRoutingTests(unittest.TestCase):
    def test_everyday_question_uses_general_task(self):
        self.assertEqual(
            DoomAgent.detect_task("Explain photosynthesis simply."),
            "general",
        )

    def test_clear_coding_request_uses_coding_task(self):
        self.assertEqual(
            DoomAgent.detect_task(
                "Write a Python script to rename files."
            ),
            "coding",
        )

    def test_code_block_uses_coding_task(self):
        message = (
            "What does this do?\\n"
            "```python\\n"
            "def greet():\\n"
            "    pass\\n"
            "```"
        )
        self.assertEqual(DoomAgent.detect_task(message), "coding")

    def test_linux_help_is_not_automatically_coding(self):
        self.assertEqual(
            DoomAgent.detect_task(
                "How do I check disk space in Linux?"
            ),
            "general",
        )

    def test_general_cybersecurity_question_uses_general_task(self):
        self.assertEqual(
            DoomAgent.detect_task(
                "Explain what a firewall does."
            ),
            "general",
        )


if __name__ == "__main__":
    unittest.main()
