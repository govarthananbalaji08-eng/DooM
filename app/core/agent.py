
from app.core.llm import LLM
from app.core.memory import Memory


class DoomAgent:

    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()

        self.system_prompt = """
        You are DOOM, an intelligent personal AI agent.

        Your responsibilities:
        - Assist with daily activities.
        - Help with cybersecurity learning.
        - Generate and explain programming code.
        - Research technology and AI topics.
        - Help create software projects.
        - Assist with college assignments.

        User preferences:
        - Linux and Parrot OS.
        - Python programming.
        - Cybersecurity.
        - Artificial intelligence.

        Behaviour:
        - Be accurate and practical.
        - Explain complex concepts step by step.
        - Never claim to perform actions you did not perform.
        - Ask for permission before external or destructive actions.
        """

    def chat(self, message):

        self.memory.save("user", message)

        history = self.memory.get_history()

        messages = [
            {"role": "system", "content": self.system_prompt}
        ] + history

        response = self.llm.generate(messages)

        self.memory.save("assistant", response)

        return response
