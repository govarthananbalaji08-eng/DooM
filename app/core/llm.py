"""Ollama LLM client with DOOM model management."""

import requests

from app.core.model_manager import ModelManager, ModelManagerError


class LLM:
    def __init__(
        self,
        model=None,
        model_manager=None,
    ):
        self.model_manager = model_manager or ModelManager()
        self.model = model
        self.url = "http://localhost:11434/api/chat"

    def generate(self, messages, task="general"):
        try:
            if self.model:
                selected_model = self.model
            else:
                selected_model = (
                    self.model_manager.resolve_available_model(task)
                )

            payload = {
                "model": selected_model,
                "messages": messages,
                "stream": False,
            }

            # Hold the switching lock throughout inference.
            with self.model_manager.using_model(selected_model):
                response = requests.post(
                    self.url,
                    json=payload,
                    timeout=180,
                )

                response.raise_for_status()
                result = response.json()

                return result["message"]["content"]

        except ModelManagerError as error:
            return f"DOOM model error: {error}"

        except (
            requests.RequestException,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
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
                ),
            },
            {
                "role": "user",
                "content": message,
            },
        ]

        try:
            title = self.generate(messages, task="general").strip()

            if title.lower().startswith("doom "):
                return None

            title = title.strip('"\'`').strip()

            if not title or len(title) > 70:
                return None

            return title

        except (AttributeError, TypeError, ValueError):
            return None
