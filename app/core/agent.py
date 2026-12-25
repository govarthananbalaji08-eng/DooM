
from app.core.llm import LLM
from app.core.memory import Memory


class DoomAgent:

    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()

        self.system_prompt = """
You are DOOM, a personal AI assistant.

Use the conversation history provided to answer questions
about previous messages.

Your responsibilities:
- Help with daily tasks.
- Assist with Linux and programming.
- Research technology and cybersecurity.
- Generate and explain code.
- Help develop software projects.

Be accurate, helpful and practical.
Explain difficult concepts step by step.
"""

    def chat(self, message, session_id):

        history = self.memory.get_history(session_id)

        # Handle simple memory questions directly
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
                response = "There are no previous messages in this conversation."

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
