import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.model_manager import ModelManager, ModelManagerError


class ModelManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_path = Path(self.temp_dir.name) / "models.json"
        self.manager = ModelManager(config_path=self.config_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_default_configuration(self):
        self.assertEqual(self.manager.config["mode"], "auto")
        self.assertEqual(
            self.manager.resolve_model("general"),
            "qwen2.5:3b",
        )

    def test_automatic_task_selection(self):
        self.manager.set_task_model("coding", "qwen2.5-coder:3b")
        self.assertEqual(
            self.manager.resolve_model("coding"),
            "qwen2.5-coder:3b",
        )

    def test_manual_model_selection(self):
        self.manager.set_manual_model("qwen2.5:3b")
        self.manager.set_mode("manual")
        self.manager.set_task_model("coding", "another-model")

        self.assertEqual(
            self.manager.resolve_model("coding"),
            "qwen2.5:3b",
        )

    def test_configuration_persists(self):
        self.manager.set_mode("manual")
        self.manager.set_manual_model("qwen2.5:3b")

        reloaded = ModelManager(config_path=self.config_path)

        self.assertEqual(reloaded.config["mode"], "manual")
        self.assertEqual(
            reloaded.resolve_model(),
            "qwen2.5:3b",
        )

    def test_invalid_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.set_mode("invalid")

    def test_empty_model_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.set_default_model(" ")

    def test_installed_model_discovery(self):
        with patch(
            "app.core.model_manager.requests.get"
        ) as mock_get:
            mock_get.return_value.json.return_value = {
                "models": [
                    {"name": "qwen2.5:3b"},
                    {"name": "nomic-embed-text:latest"},
                ]
            }
            mock_get.return_value.raise_for_status.return_value = None

            names = self.manager.installed_model_names()

        self.assertEqual(
            names,
            ["qwen2.5:3b", "nomic-embed-text:latest"],
        )

    def test_resolve_model_reloads_external_changes(self):
        other_process = ModelManager(config_path=self.config_path)
        other_process.set_manual_model("qwen2.5-coder:3b")
        other_process.set_mode("manual")

        self.assertEqual(
            self.manager.resolve_model("general"),
            "qwen2.5-coder:3b",
        )

    def test_invalid_configuration_is_rejected(self):
        self.config_path.write_text(
            json.dumps({"mode": "invalid"}),
            encoding="utf-8",
        )

        with self.assertRaises(ModelManagerError):
            ModelManager(config_path=self.config_path)
    def test_model_capabilities_from_ollama(self):
        from unittest.mock import Mock, patch

        response = Mock()
        response.json.return_value = {
            "capabilities": ["completion", "tools"]
        }

        with patch(
            "app.core.model_manager.requests.post",
            return_value=response,
        ):
            result = self.manager.model_capabilities("qwen2.5:3b")

        self.assertIn("completion", result)
        self.assertIn("tools", result)

    def test_chat_models_exclude_embedding_only_models(self):
        with (
            patch.object(
                self.manager,
                "installed_model_names",
                return_value=["qwen2.5:3b", "nomic-embed-text:latest"],
            ),
            patch.object(
                self.manager,
                "model_capabilities",
                side_effect=[["completion"], ["embedding"]],
            ),
        ):
            result = self.manager.chat_model_names()

        self.assertEqual(result, ["qwen2.5:3b"])

    def test_embedding_models_are_detected(self):
        with (
            patch.object(
                self.manager,
                "installed_model_names",
                return_value=["qwen2.5:3b", "nomic-embed-text:latest"],
            ),
            patch.object(
                self.manager,
                "model_capabilities",
                side_effect=[["completion"], ["embedding"]],
            ),
        ):
            result = self.manager.embedding_model_names()

        self.assertEqual(result, ["nomic-embed-text:latest"])

if __name__ == "__main__":
    unittest.main()
