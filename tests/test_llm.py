import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

from app.core.llm import LLM
from app.core.model_manager import ModelManagerError


class FakeModelManager:
    def __init__(self, selected="qwen2.5:3b"):
        self.selected = selected
        self.used_models = []

    def resolve_available_model(self, task="general"):
        return self.selected

    @contextmanager
    def using_model(self, model_name):
        self.used_models.append(model_name)
        yield


class LLMTests(unittest.TestCase):
    def setUp(self):
        self.manager = FakeModelManager()
        self.llm = LLM(model_manager=self.manager)
        self.messages = [
            {"role": "user", "content": "Hello DOOM"}
        ]

    def test_generate_uses_selected_model(self):
        response = Mock()
        response.json.return_value = {
            "message": {"content": "Hello from DOOM"}
        }

        with patch("app.core.llm.requests.post", return_value=response) as post:
            result = self.llm.generate(self.messages, task="coding")

        self.assertEqual(result, "Hello from DOOM")
        self.assertEqual(self.manager.used_models, ["qwen2.5:3b"])
        self.assertEqual(
            post.call_args.kwargs["json"]["model"],
            "qwen2.5:3b",
        )

    def test_explicit_model_overrides_automatic_selection(self):
        llm = LLM(model="custom-model", model_manager=self.manager)
        response = Mock()
        response.json.return_value = {
            "message": {"content": "Custom model response"}
        }

        with patch("app.core.llm.requests.post", return_value=response) as post:
            result = llm.generate(self.messages)

        self.assertEqual(result, "Custom model response")
        self.assertEqual(
            post.call_args.kwargs["json"]["model"],
            "custom-model",
        )
        self.assertEqual(self.manager.used_models, ["custom-model"])

    def test_model_manager_error_is_reported(self):
        manager = Mock()
        manager.resolve_available_model.side_effect = ModelManagerError(
            "Model unavailable"
        )
        llm = LLM(model_manager=manager)

        with patch("app.core.llm.requests.post") as post:
            result = llm.generate(self.messages)

        self.assertIn("DOOM model error", result)
        self.assertIn("Model unavailable", result)
        post.assert_not_called()

    def test_connection_error_is_reported(self):
        import requests

        with patch(
            "app.core.llm.requests.post",
            side_effect=requests.ConnectionError("Test connection failure"),
        ):
            result = self.llm.generate(self.messages)

        self.assertIn("DOOM connection error", result)


if __name__ == "__main__":
    unittest.main()
