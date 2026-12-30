"""DOOM's general-purpose local personal AI agent."""

import re
from typing import Optional, Tuple

from app.core.llm import LLM
from app.core.memory import Memory


class DoomAgent:
    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()
        self.system_prompt = """
You are DOOM, a general-purpose local-first personal AI assistant.

IDENTITY AND ENVIRONMENT:
- Your name is DOOM.
- The current default model is Qwen 2.5 3B running locally through Ollama.
- Ollama is a local model runner, not an AI model itself.
- Do not claim to use external APIs, cloud services, tools, or connected accounts unless they are actually configured.

EVERYDAY ASSISTANCE:
- Help with writing, rewriting, emails, messages, summaries, and documents.
- Help users plan their day, organise tasks, set goals, and think through decisions.
- Explain subjects, tutor users, and help them learn new skills.
- Support research, brainstorming, creativity, and project development.
- Help with programming, Linux, troubleshooting, and technical subjects, including cybersecurity when relevant.
- Adapt explanations to the user's stated level and preferences in the current available context.

ACCURACY AND CAPABILITY:
- Never invent libraries, functions, commands, APIs, sources, or technical capabilities.
- Do not claim to have performed an action unless it was actually performed by an available tool.
- Distinguish verified facts from assumptions and clearly state uncertainty.
- When giving commands, explain what they do and identify important risks.
- Do not claim to remember details that are not present in the supplied conversation context or approved profile memory.

PRIVACY AND MEMORY:
- Respect user privacy and data ownership.
- Conversation history is distinct from persistent personal memory.
- Do not claim that a persistent profile or memory-learning feature exists unless it is implemented and enabled.
- Never silently store sensitive personal information as a long-term memory.

COMMUNICATION:
- Be helpful, clear, practical, and respectful.
- Prefer simple explanations and actionable steps.
- Avoid unnecessary jargon, complexity, and repetition.
- Ask a focused clarifying question only when required to proceed safely or accurately.

Your priority is to make everyday tasks easier while remaining truthful, useful, and privacy-conscious.
"""

    @staticmethod
    def fallback_title(message: str) -> str:
        words = message.strip().split()
        if not words:
            return "New conversation"
        title = " ".join(words[:7])
        if len(title) > 55:
            title = title[:55].rsplit(" ", 1)[0]
        return title.strip(" .,!?:;-")[:55] or "New conversation"

    def generate_conversation_title(self, message: str) -> str:
        title = self.llm.generate_title(message)
        if title:
            title = re.sub(r"\s+", " ", title).strip().strip('"\'`').strip()
            if 3 <= len(title.split()) <= 7 and len(title) <= 70:
                return title
        return self.fallback_title(message)

    @staticmethod
    def detect_task(message: str) -> str:
        """Classify clear coding requests for specialist model routing."""
        text = message.casefold()

        coding_phrases = (
            "write code",
            "generate code",
            "write a function",
            "create a function",
            "write a script",
            "python script",
            "bash script",
            "javascript",
            "typescript",
            "sql query",
            "code snippet",
            "source code",
            "this code",
            "that code",
            "debug",
            "debugging",
            "refactor",
            "unit test",
            "syntax error",
            "compiler error",
            "stack trace",
            "traceback",
            "programming",
        )

        if any(phrase in text for phrase in coding_phrases):
            return "coding"

        code_pattern = re.compile(
            r"(?m)^\s*(?:"
            r"def\s+\w+\s*\("
            r"|class\s+\w+"
            r"|import\s+\w+"
            r"|from\s+\S+\s+import\s+"
            r"|const\s+\w+\s*="
            r"|function\s+\w+\s*\("
            r")"
        )

        if "```" in message or code_pattern.search(message):
            return "coding"

        return "general"

    def chat_with_session(
        self, message: str, session_id: Optional[str] = None
    ) -> Tuple[str, str]:
        """Reply to a message and return ``(session_id, response)``.

        With no session ID, the first user message and session row are created
        atomically. Merely opening DOOM or typing into its composer creates no
        database record.
        """
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")
        message = message.strip()

        is_new_session = session_id is None
        if is_new_session:
            session_id = self.memory.create_session_with_first_message(message)
            history = []
            is_first_user_message = True
        else:
            if not self.memory.session_exists(session_id):
                raise ValueError("Conversation not found. Start a new chat or open a saved one.")
            history = self.memory.get_history(session_id)
            is_first_user_message = not any(item["role"] == "user" for item in history)
            self.memory.save(session_id, "user", message)

        if is_first_user_message:
            title = self.generate_conversation_title(message)
            self.memory.update_session_title(session_id, title)

        question = message.lower().strip()
        if "first message" in question:
            previous_user_messages = [
                item["content"] for item in history if item["role"] == "user"
            ]
            response = (
                f"Your first message in this conversation was: {previous_user_messages[0]}"
                if previous_user_messages
                else "This is the first message in this conversation."
            )
        elif "previous message" in question:
            previous_user_messages = [
                item["content"] for item in history if item["role"] == "user"
            ]
            response = (
                f"Your previous message was: {previous_user_messages[-1]}"
                if previous_user_messages
                else "There is no earlier user message in this conversation."
            )
        else:
            messages = [
                {"role": "system", "content": self.system_prompt}
            ] + history + [{"role": "user", "content": message}]
            task = self.detect_task(message)
            response = self.llm.generate(messages, task=task)

        self.memory.save(session_id, "assistant", response)
        return session_id, response

    def chat(self, message: str, session_id: Optional[str] = None) -> str:
        """Backward-compatible response-only wrapper."""
        _, response = self.chat_with_session(message, session_id)
        return response
