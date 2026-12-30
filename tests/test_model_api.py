import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.api import server


class FakeModelManager:
    def __init__(self):
        self.config = {
            "mode": "auto",
            "default_model": "qwen2.5:3b",
            "manual_model": None,
            "task_models": {
                "general": "qwen2.5:3b",
                "coding": "qwen2.5-coder:3b",
            },
        }
        self.installed = [
            "qwen2.5:3b",
            "nomic-embed-text:latest",
        ]
        self.active = [{"name": "qwen2.5:3b"}]
        self.saved = False
        self.unloaded = []

    def reload_config(self):
        """Test double: preferences are already held in memory."""
        return self.config

    def installed_model_names(self):
        return self.installed

    def list_active_models(self):
        return self.active

    def chat_model_names(self):
        return ["qwen2.5:3b"]

    def embedding_model_names(self):
        return ["nomic-embed-text:latest"]

    def resolve_available_model(self, task):
        if self.config["mode"] == "manual":
            return self.config["manual_model"] or self.config["default_model"]

        selected = self.config["task_models"].get(
            task, self.config["default_model"]
        )
        return selected if selected in self.installed else self.config["default_model"]

    def save_config(self):
        self.saved = True

    def unload_model(self, model_name):
        self.unloaded.append(model_name)
        self.active = [
            item for item in self.active
            if item.get("name") != model_name
        ]


class ModelAPITests(unittest.TestCase):
    def setUp(self):
        self.manager = FakeModelManager()
        self.patcher = patch.object(
            server.doom.llm,
            "model_manager",
            self.manager,
        )
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def test_get_model_settings(self):
        result = server.get_model_settings()

        self.assertEqual(result["mode"], "auto")
        self.assertIn("qwen2.5:3b", result["installed_models"])
        self.assertEqual(result["active_models"], ["qwen2.5:3b"])

    def test_update_model_settings(self):
        request = server.ModelSettingsRequest(
            mode="manual",
            manual_model="qwen2.5:3b",
        )

        result = server.update_model_settings(request)

        self.assertEqual(result["mode"], "manual")
        self.assertEqual(result["manual_model"], "qwen2.5:3b")
        self.assertTrue(self.manager.saved)

    def test_uninstalled_model_is_rejected(self):
        request = server.ModelSettingsRequest(
            default_model="not-installed",
        )

        with self.assertRaises(HTTPException) as error:
            server.update_model_settings(request)

        self.assertEqual(error.exception.status_code, 400)
        self.assertFalse(self.manager.saved)

    def test_embedding_model_is_rejected_for_chat(self):
        request = server.ModelSettingsRequest(
            default_model="nomic-embed-text:latest",
        )

        with self.assertRaises(HTTPException) as error:
            server.update_model_settings(request)

        self.assertEqual(error.exception.status_code, 400)
        self.assertFalse(self.manager.saved)

    def test_active_model_can_be_unloaded(self):
        request = server.UnloadModelRequest(
            model_name="qwen2.5:3b"
        )

        server.unload_active_model(request)

        self.assertEqual(self.manager.unloaded, ["qwen2.5:3b"])

    def test_inactive_model_cannot_be_unloaded(self):
        request = server.UnloadModelRequest(
            model_name="not-active"
        )

        with self.assertRaises(HTTPException) as error:
            server.unload_active_model(request)

        self.assertEqual(error.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
