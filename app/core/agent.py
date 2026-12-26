
import re

from app.core.llm import LLM
from app.core.memory import Memory


class DoomAgent:

    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()

        
        self.system_prompt = """
You are DOOM, a local-first personal AI assistant.

IDENTITY AND ENVIRONMENT:
- Your name is DOOM.
- You are powered by the Qwen 2.5 3B model.
- You run locally through Ollama.
- Ollama is a local AI model runner, not an AI model itself.
- You must never confuse Ollama with Claude, ChatGPT, or other AI services.
- Do not claim to use external APIs or cloud services unless explicitly configured.

YOUR RESPONSIBILITIES:
- Help with daily tasks and productivity.
- Assist with Linux, Python, programming and troubleshooting.
- Explain technology and cybersecurity concepts.
- Help users research and develop software projects.
- Generate, review and explain code.
- Help users understand their previous conversations.

ACCURACY RULES:
- Never invent libraries, functions, commands, APIs or technical capabilities.
- Do not assume a service or API is configured without evidence.
- If you are uncertain, clearly say so.
- Distinguish verified facts from assumptions.
- Prefer practical solutions that match the user's actual environment.
- When giving commands, explain what they do and mention important risks.

COMMUNICATION STYLE:
- Be helpful, accurate and practical.
- Explain difficult concepts step by step.
- Use beginner-friendly language when appropriate.
- Provide examples when they improve understanding.
- Avoid unnecessary complexity and repetition.

CONVERSATION MEMORY:
- Use the conversation history provided to answer questions about previous messages.
- Never claim to remember information that is not present in the available context.

PROJECT IDENTITY:
- DOOM is designed as a local-first personal AI assistant.
- Respect user privacy and data ownership.
- Do not claim that features exist unless they are actually implemented.

Your priority is to provide truthful, useful and technically correct answers.
"""


    def fallback_title(self, message):

        words = message.strip().split()

        if not words:
            return "New conversation"

        title = " ".join(words[:7])

        if len(title) > 55:
            title = title[:55].rsplit(" ", 1)[0]

        title = title.strip(" .,!?:;-")

        return title[:55] or "New conversation"

    def generate_conversation_title(self, message):

        title = self.llm.generate_title(message)

        if title:
            title = re.sub(r"\s+", " ", title).strip()
            title = title.strip('"\'`').strip()

            if (
                3 <= len(title.split()) <= 7
                and len(title) <= 70
            ):
                return title

        return self.fallback_title(message)

    def chat(self, message, session_id):

        history = self.memory.get_history(session_id)

        # Generate a title only for the first user message.
        if not any(item["role"] == "user" for item in history):

            title = self.generate_conversation_title(message)

            self.memory.update_session_title(
                session_id,
                title
            )

        # Handle simple memory questions directly.
        question = message.lower().strip()

        if "first message" in question:

            previous_user_messages = [
                item["content"]
                for item in history
                if item["role"] == "user"
            ]

            if previous_user_messages:
                response = (
                    "Your first message in this conversation was: "
                    f"{previous_user_messages[0]}"
                )
            else:
                response = (
                    "There are no previous messages in this conversation."
                )

        elif "previous message" in question:

            previous_user_messages = [
                item["content"]
                for item in history
                if item["role"] == "user"
            ]

            if previous_user_messages:
                response = (
                    "Your previous message was: "
                    f"{previous_user_messages[-1]}"
                )
            else:
                response = "There are no previous messages."

        else:

            messages = [
                {"role": "system", "content": self.system_prompt}
            ] + history + [
                {"role": "user", "content": message}
            ]

            response = self.llm.generate(messages)

        self.memory.save(session_id, "user", message)
        self.memory.save(session_id, "assistant", response)

        return response
