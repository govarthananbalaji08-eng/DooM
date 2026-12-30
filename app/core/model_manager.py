"""Model discovery, routing and resource management for DOOM."""

import json
import fcntl
from contextlib import contextmanager
import os
from pathlib import Path
from threading import RLock
from typing import Any

import requests


DEFAULT_MODEL = "qwen2.5:3b"
CODING_MODEL = "qwen2.5-coder:3b"
OLLAMA_URL = "http://localhost:11434"


class ModelManagerError(RuntimeError):
    """Raised when model configuration or Ollama operations fail."""


class ModelManager:
    """Manages local Ollama models and DOOM's model preferences."""

    def __init__(
        self,
        base_url: str = OLLAMA_URL,
        config_path: Path | str | None = None,
        timeout: int = 10,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._switch_lock = RLock()

        if config_path is not None:
            self.config_path = Path(config_path).expanduser()
        else:
            config_home = Path(
                os.environ.get(
                    "XDG_CONFIG_HOME",
                    str(Path.home() / ".config"),
                )
            ).expanduser()
            self.config_path = config_home / "doom" / "models.json"

        self.config = self._load_config()
        self.lock_path = self.config_path.with_name("model-manager.lock")

    @staticmethod
    def _default_config() -> dict[str, Any]:
        return {
            "mode": "auto",
            "default_model": DEFAULT_MODEL,
            "manual_model": None,
            "task_models": {
                "general": DEFAULT_MODEL,
                "coding": CODING_MODEL,
            },
        }

    def _load_config(self) -> dict[str, Any]:
        defaults = self._default_config()

        if not self.config_path.exists():
            return defaults

        try:
            with self.config_path.open("r", encoding="utf-8") as file:
                config = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise ModelManagerError(
                f"Could not read model configuration: {error}"
            ) from error

        if not isinstance(config, dict):
            raise ModelManagerError(
                "Model configuration must be a JSON object."
            )

        tasks = config.get("task_models", {})
        if not isinstance(tasks, dict):
            raise ModelManagerError("task_models must be a JSON object.")

        defaults.update(config)
        defaults["task_models"] = {
            **self._default_config()["task_models"],
            **tasks,
        }

        if defaults["mode"] not in ("auto", "manual"):
            raise ModelManagerError(
                "Model mode must be 'auto' or 'manual'."
            )

        for key in ("default_model",):
            if not isinstance(defaults[key], str) or not defaults[key].strip():
                raise ModelManagerError(
                    f"{key} must be a non-empty model name."
                )

        manual = defaults["manual_model"]
        if manual is not None and (
            not isinstance(manual, str) or not manual.strip()
        ):
            raise ModelManagerError(
                "manual_model must be a model name or null."
            )

        for task, model in defaults["task_models"].items():
            if (
                not isinstance(task, str)
                or not task.strip()
                or not isinstance(model, str)
                or not model.strip()
            ):
                raise ModelManagerError(
                    "Invalid task-to-model mapping."
                )

        return defaults

    def reload_config(self) -> dict[str, Any]:
        """Refresh preferences changed by another DOOM process."""
        self.config = self._load_config()
        return self.config

    def save_config(self) -> None:
        """Write preferences atomically outside the project directory."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.config_path.with_suffix(".json.tmp")

        try:
            with temporary_path.open("w", encoding="utf-8") as file:
                json.dump(self.config, file, indent=2)
                file.write("\n")
            temporary_path.replace(self.config_path)
        except OSError as error:
            raise ModelManagerError(
                f"Could not save model configuration: {error}"
            ) from error

    def list_models(self) -> list[dict[str, Any]]:
        """Return models installed in Ollama."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ModelManagerError(
                f"Could not retrieve Ollama models: {error}"
            ) from error

        models = payload.get("models", [])
        if not isinstance(models, list):
            raise ModelManagerError("Invalid Ollama model list.")

        return models

    def installed_model_names(self) -> list[str]:
        names = []
        for model in self.list_models():
            name = model.get("name") or model.get("model")
            if isinstance(name, str) and name:
                names.append(name)
        return names

    def model_capabilities(self, model_name: str) -> list[str]:
        """Retrieve capabilities advertised by Ollama for a model."""
        try:
            response = requests.post(
                f"{self.base_url}/api/show",
                json={"model": model_name},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ModelManagerError(
                f"Could not inspect model '{model_name}': {error}"
            ) from error

        capabilities = payload.get("capabilities", [])
        if not isinstance(capabilities, list):
            raise ModelManagerError(
                f"Invalid capabilities returned for '{model_name}'."
            )

        return [
            capability for capability in capabilities
            if isinstance(capability, str)
        ]

    def chat_model_names(self) -> list[str]:
        """Return only models supporting text completion."""
        return [
            name for name in self.installed_model_names()
            if "completion" in self.model_capabilities(name)
        ]

    def embedding_model_names(self) -> list[str]:
        """Return installed models supporting embeddings."""
        return [
            name for name in self.installed_model_names()
            if "embedding" in self.model_capabilities(name)
        ]

    def is_installed(self, model_name: str) -> bool:
        return model_name in self.installed_model_names()

    def list_active_models(self) -> list[dict[str, Any]]:
        """Return models currently loaded in Ollama memory."""
        try:
            response = requests.get(
                f"{self.base_url}/api/ps",
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ModelManagerError(
                f"Could not retrieve active Ollama models: {error}"
            ) from error

        models = payload.get("models", [])
        if not isinstance(models, list):
            raise ModelManagerError("Invalid active-model list.")

        return models

    def resolve_model(self, task: str = "general") -> str:
        self.reload_config()
        """Select a model according to automatic or manual mode."""
        if self.config["mode"] == "manual":
            return (
                self.config["manual_model"]
                or self.config["default_model"]
            )

        return self.config["task_models"].get(
            task,
            self.config["default_model"],
        )

    def resolve_available_model(self, task: str = "general") -> str:
        """Select an installed model, with a safe automatic fallback."""
        selected = self.resolve_model(task)
        chat_models = set(self.chat_model_names())

        if selected in chat_models:
            return selected

        if self.config["mode"] == "manual":
            raise ModelManagerError(
                f"Manually selected model '{selected}' is not installed "
                "or does not support chat completion."
            )

        fallback = self.config["default_model"]
        if fallback in chat_models:
            return fallback

        if DEFAULT_MODEL in chat_models:
            return DEFAULT_MODEL

        raise ModelManagerError(
            "No usable model is installed. Install the configured default "
            f"or fallback model '{DEFAULT_MODEL}'."
        )

    @contextmanager
    def _process_lock(self):
        """Coordinate model operations across DOOM processes on Linux."""
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            lock_file = self.lock_path.open("a+")
        except OSError as error:
            raise ModelManagerError(
                f"Could not open model lock file: {error}"
            ) from error

        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            lock_file.close()

    @contextmanager
    def using_model(self, model_name: str):
        """Prevent other DOOM processes switching models during inference."""
        with self._switch_lock:
            with self._process_lock():
                active_models = self.list_active_models()

                for model in active_models:
                    active_name = model.get("name") or model.get("model")
                    if active_name and active_name != model_name:
                        self._unload_model_request(active_name)

                yield

    def activate_model(self, model_name: str) -> None:
        """Compatibility helper for callers that only need activation."""
        with self.using_model(model_name):
            pass

    def _unload_model_request(self, model_name: str) -> None:
        """Send the unload request while the process lock is already held."""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={"model": model_name, "keep_alive": 0},
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as error:
            raise ModelManagerError(
                f"Could not unload model '{model_name}': {error}"
            ) from error

    def unload_model(self, model_name: str) -> None:
        """Unload a model without racing another DOOM inference request."""
        with self._switch_lock:
            with self._process_lock():
                self._unload_model_request(model_name)

    def set_mode(self, mode: str) -> None:
        if mode not in ("auto", "manual"):
            raise ValueError("Mode must be 'auto' or 'manual'.")
        self.config["mode"] = mode
        self.save_config()

    def set_default_model(self, model_name: str) -> None:
        if not model_name or not model_name.strip():
            raise ValueError("Model name cannot be empty.")
        self.config["default_model"] = model_name.strip()
        self.save_config()

    def set_manual_model(self, model_name: str) -> None:
        if not model_name or not model_name.strip():
            raise ValueError("Model name cannot be empty.")
        self.config["manual_model"] = model_name.strip()
        self.save_config()

    def set_task_model(self, task: str, model_name: str) -> None:
        if not task or not task.strip():
            raise ValueError("Task name cannot be empty.")
        if not model_name or not model_name.strip():
            raise ValueError("Model name cannot be empty.")

        self.config["task_models"][task.strip()] = model_name.strip()
        self.save_config()
