
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.agent import DoomAgent

app = FastAPI(
    title="DOOM AI",
    description="Personal AI Agent API",
    version="0.2.0"
)

app.mount(
    "/static",
    StaticFiles(directory="web/static"),
    name="static"
)

templates = Jinja2Templates(directory="web/templates")

doom = DoomAgent()


class ChatRequest(BaseModel):
    message: str
    session_id: str


@app.get("/")
def home():
    return {
        "name": "DOOM",
        "status": "online",
        "version": "0.2.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )


@app.post("/sessions")
def create_session():
    session_id = doom.memory.create_session()

    return {"session_id": session_id}


@app.get("/sessions")
def list_sessions():
    sessions = doom.memory.list_sessions()

    return {
        "sessions": [
            {
                "id": s[0],
                "title": s[1],
                "created_at": s[2],
                "last_message": s[3]
            }
            for s in sessions
        ]
    }


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    sessions = doom.memory.list_sessions()

    if not any(s[0] == session_id for s in sessions):
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "messages": doom.memory.get_history(session_id)
    }


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    deleted = doom.memory.delete_session(session_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")

    return {"status": "deleted"}


@app.post("/chat")
def chat(request: ChatRequest):

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Empty message")

    sessions = doom.memory.list_sessions()

    if not any(s[0] == request.session_id for s in sessions):
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        response = doom.chat(
            request.message,
            request.session_id
        )

        return {"response": response}

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="AI processing failed"
        ) from error
