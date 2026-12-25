from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi import Request
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.core.agent import DoomAgent

app = FastAPI(
    title="DOOM AI",
    description="Personal AI Agent API",
    version="0.1.0"
)

# One shared agent instance
doom = DoomAgent()


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {
        "name": "DOOM",
        "status": "online",
        "version": "0.1.0"
    }
app.mount(
    "/static",
    StaticFiles(directory="web/static"),
    name="static"
)

templates = Jinja2Templates(directory="web/templates")



@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )

@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/chat")
def chat(request: ChatRequest):

    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:
        response = doom.chat(request.message)

        return {
            "user_message": request.message,
            "response": response
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="AI processing failed"
        ) from error


@app.get("/history")
def history():
    return {
        "conversations": doom.memory.get_history()
    }
