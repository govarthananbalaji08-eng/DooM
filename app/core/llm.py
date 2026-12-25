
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
