
import requests


class LLM:

    def __init__(self, model="qwen2.5:3b"):
        self.model = model
        self.url = "http://localhost:11434/api/chat"

    def generate(self, messages):

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }

        try:
            response = requests.post(
                self.url,
                json=payload,
                timeout=180
            )

            response.raise_for_status()

            result = response.json()

            return result["message"]["content"]

        except requests.RequestException as error:
            return f"DOOM connection error: {error}"

    def generate_title(self, message):

        messages = [
            {
                "role": "system",
                "content": (
                    "Generate a concise conversation title "
                    "based on the user's message. "
                    "Use 3 to 7 words. "
                    "Return only the title, without quotes "
                    "or explanations."
                )
            },
            {
                "role": "user",
                "content": message
            }
        ]

        try:
            response = requests.post(
                self.url,
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False
                },
                timeout=60
            )

            response.raise_for_status()

            result = response.json()

            title = result["message"]["content"].strip()

            if title.lower().startswith("doom connection error"):
                return None

            title = title.strip('"\'`').strip()

            if not title or len(title) > 70:
                return None

            return title

        except (
            requests.RequestException,
            KeyError,
            TypeError,
            ValueError
        ):
            return None
