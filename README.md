# DOOM — Personal Intelligence System

DOOM is a general-purpose, local-first personal AI assistant with a terminal interface and a web dashboard. The default model runs locally through Ollama.

## Design principles

- Everyday assistance first: writing, learning, planning, organisation, creativity, research, and projects.
- Local-first by default: conversations are stored in the local SQLite database.
- CLI and web share the same agent, conversation service, and database.
- Empty drafts are not saved. A conversation is created only when the first message is sent.
- Conversation history and persistent personal memory are different. Persistent profile/memory features must remain user-controlled and require explicit approval before saving.
- External tools and model providers are optional future capabilities, not requirements for the local assistant.

## Requirements

- Python 3.11 or newer
- Ollama with `qwen2.5:3b` pulled locally
- Dependencies from `requirements.txt`

## Setup

```bash
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
ollama pull qwen2.5:3b
```

## Run the terminal interface

```bash
source venv/bin/activate
python -m app.cli.tui
```

CLI commands:

- `/new` — start an unsaved draft
- `/history` — list saved conversations
- `/open 1` — open a conversation from the history list
- `/delete 1` — delete a conversation after confirmation
- `/help` — show commands
- `/exit` — quit DOOM

## Run the web dashboard

```bash
source venv/bin/activate
uvicorn app.api.server:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/dashboard`. The web sidebar shows saved conversation history. Each page launch starts with a fresh unsaved draft; previous conversations remain available in the sidebar.

## Conversation persistence

The CLI and web dashboard both call `DoomAgent.chat_with_session`. When no session ID is supplied, the first user message and new session row are inserted in one SQLite transaction. Opening the app, typing into the composer, or starting a new draft does not create a saved conversation. Empty legacy session rows are hidden from conversation history; existing message history is preserved.

Database location: `database/doom.db`. Do not commit this file, credentials, `.env` files, or the virtual environment.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q app
node --check web/static/app.js
```
