from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.agent import DoomAgent
from app.core.model_manager import ModelManagerError


ROOT_DIR = Path(__file__).resolve().parents[2]

app = FastAPI(
    title="DOOM AI",
    description="Local-first personal AI assistant",
    version="0.4.0",
)
app.mount(
    "/static",
    StaticFiles(directory=str(ROOT_DIR / "web" / "static")),
    name="static",
)
templates = Jinja2Templates(directory=str(ROOT_DIR / "web" / "templates"))
doom = DoomAgent()


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ModelSettingsRequest(BaseModel):
    mode: str | None = None
    default_model: str | None = None
    manual_model: str | None = None
    task_models: dict[str, str] | None = None


class UnloadModelRequest(BaseModel):
    model_name: str


def _model_status():
    manager = doom.llm.model_manager
    manager.reload_config()

    try:
        installed = manager.installed_model_names()
        chat_models = manager.chat_model_names()
        embedding_models = manager.embedding_model_names()
        active = manager.list_active_models()
    except ModelManagerError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    def resolve(task):
        try:
            return manager.resolve_available_model(task)
        except ModelManagerError:
            return None

    active_names = [
        item.get("name") or item.get("model")
        for item in active
        if item.get("name") or item.get("model")
    ]

    return {
        "mode": manager.config["mode"],
        "default_model": manager.config["default_model"],
        "manual_model": manager.config["manual_model"],
        "task_models": manager.config["task_models"],
        "installed_models": installed,
        "chat_models": chat_models,
        "embedding_models": embedding_models,
        "active_models": active_names,
        "selected_models": {
            "general": resolve("general"),
            "coding": resolve("coding"),
        },
    }


@app.get("/models")
def get_model_settings():
    """Return shared DOOM model preferences and Ollama model status."""
    return _model_status()


@app.put("/models")
def update_model_settings(request: ModelSettingsRequest):
    """Update model preferences without allowing unavailable selections."""
    manager = doom.llm.model_manager
    manager.reload_config()

    try:
        chat_models = set(manager.chat_model_names())
    except ModelManagerError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No settings supplied.")

    if "mode" in updates:
        if updates["mode"] not in {"auto", "manual"}:
            raise HTTPException(
                status_code=400,
                detail="Mode must be 'auto' or 'manual'.",
            )

    for field in ("default_model", "manual_model"):
        if field not in updates:
            continue

        name = updates[field]

        if field == "manual_model" and name is None:
            continue

        if not isinstance(name, str) or not name.strip():
            raise HTTPException(
                status_code=400,
                detail=f"{field} must be a non-empty model name.",
            )

        if name not in chat_models:
            raise HTTPException(
                status_code=400,
                detail=f"Model '{name}' is not installed or does not support chat.",
            )

    if "task_models" in updates:
        task_models = updates["task_models"]

        if not isinstance(task_models, dict):
            raise HTTPException(status_code=400, detail="Invalid task models.")

        for task, name in task_models.items():
            if not task.strip() or not name.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Task names and model names cannot be empty.",
                )

            if name not in chat_models:
                raise HTTPException(
                    status_code=400,
                    detail=f"Model '{name}' is not installed or does not support chat.",
                )

    previous = {
        **manager.config,
        "task_models": dict(manager.config["task_models"]),
    }

    updated = {
        **previous,
        "task_models": dict(previous["task_models"]),
    }

    if "mode" in updates:
        updated["mode"] = updates["mode"]

    if "default_model" in updates:
        updated["default_model"] = updates["default_model"]

    if "manual_model" in updates:
        updated["manual_model"] = updates["manual_model"]

    if "task_models" in updates:
        updated["task_models"].update(updates["task_models"])

    manager.config = updated

    try:
        manager.save_config()
    except ModelManagerError as error:
        manager.config = previous
        raise HTTPException(status_code=500, detail=str(error)) from error

    return _model_status()


@app.post("/models/unload")
def unload_active_model(request: UnloadModelRequest):
    """Unload a currently active model to release memory."""
    manager = doom.llm.model_manager

    try:
        active = manager.list_active_models()
        active_names = {
            item.get("name") or item.get("model")
            for item in active
        }

        if request.model_name not in active_names:
            raise HTTPException(
                status_code=404,
                detail="That model is not currently active.",
            )

        manager.unload_model(request.model_name)
        return _model_status()

    except ModelManagerError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error



@app.get("/")
def home():
    return {"name": "DOOM", "status": "online", "version": "0.4.0"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request},
    )


@app.post("/sessions")
def create_session():
    """Prevent empty sessions; the first /chat request creates a session."""
    raise HTTPException(
        status_code=410,
        detail="Empty conversations are not saved. Send the first message to /chat without a session_id.",
    )


@app.get("/sessions")
def list_sessions():
    sessions = doom.memory.list_sessions()
    return {
        "sessions": [
            {
                "id": session[0],
                "title": session[1],
                "created_at": session[2],
                "last_message": session[3],
            }
            for session in sessions
        ]
    }


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    if not doom.memory.session_exists(session_id) or not doom.memory.has_messages(session_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"messages": doom.memory.get_history(session_id)}


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    deleted = doom.memory.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "deleted"}


@app.post("/chat")
def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Empty message")

    try:
        session_id, response = doom.chat_with_session(
            request.message,
            request.session_id,
        )
        return {"session_id": session_id, "response": response}
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="AI processing failed",
        ) from error
