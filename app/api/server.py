from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.agent import DoomAgent


ROOT_DIR = Path(__file__).resolve().parents[2]

app = FastAPI(
    title="DOOM AI",
    description="Local-first personal AI assistant",
    version="0.3.0",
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


@app.get("/")
def home():
    return {"name": "DOOM", "status": "online", "version": "0.3.0"}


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
