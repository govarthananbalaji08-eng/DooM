# DOOM — Your Personal AI Assistant

DOOM is a general-purpose, local-first personal AI assistant. It is designed to make everyday work easier through a clean terminal interface and a web dashboard, with both interfaces sharing the same local conversation history.

The default configuration runs **Qwen 2.5 3B locally through Ollama**. DOOM does not require a cloud AI account or API key for this default setup.

> DOOM is under active development. The AI Chat experience, shared conversations and local launch commands are the current focus. Some items in the top-level module menu are placeholders while those modules are being developed.

## What DOOM can do today

- Help with everyday writing, planning, learning, research, brainstorming and projects.
- Assist with programming, Linux and technical questions when needed.
- Run as a terminal application (CLI) or a local web dashboard.
- Share the same saved conversations between the CLI and web dashboard.
- Generate conversation titles automatically.
- Render Markdown and formatted code in responses.
- Keep unsent drafts temporary. A conversation is saved only after the first message is sent.
- Keep conversation data in a local SQLite database.

### What is still being developed

The Intelligence, Tasks, Workspace and Settings areas are part of the interface direction; their full functionality is not yet implemented. Editable user profiles, approved long-term memory, multiple local profiles, external model providers and OpenClaw/tool integrations are future roadmap items. DOOM does not currently claim to provide those features.

## Installation

### Requirements

- Linux (the current development setup is Parrot OS; other distributions may need equivalent system packages).
- Python 3.11 or newer.
- Git.
- Internet access during installation to download Python dependencies.
- Ollama and the `qwen2.5:3b` model to use the default local AI configuration.

The installer creates a project-local virtual environment and registers a `doom` command under `~/.local/bin`. It does not install system packages with `sudo`, install Ollama, or download a large language model automatically.

### Get the current development branch

Until the v0.4 work is merged into the default branch, clone the development branch explicitly:

```bash
git clone --branch dev/v0.4-model-manager --single-branch https://github.com/govarthananbalaji08-eng/DooM.git
cd DooM
./install.sh
```

The installer will:

1. Check that the operating system is Linux and Python is 3.11 or newer.
2. Create or reuse the `venv` folder inside the project.
3. Install dependencies from `requirements.txt`.
4. Create a user-level `~/.local/bin/doom` launcher that invokes the project virtual environment directly.
5. Add `~/.local/bin` to the appropriate shell startup files when needed.
6. Compile the application and run the included automated tests.
7. Check whether the Ollama command is available and show next steps if it is missing.

Open a **new terminal** after installation so your shell reloads its PATH. Keep the DOOM project in the same folder after installation; if you move it, run `./install.sh` again to refresh the launcher path. In the current terminal, you can instead run:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

If virtual-environment creation fails on Debian, Ubuntu, Kali or Parrot OS, install the system support package and run the installer again:

```bash
sudo apt update
sudo apt install python3-venv python3-pip
```

### Install Ollama and the default model

Install Ollama using its official instructions: <https://ollama.com/download>.

Then download the default model:

```bash
ollama pull qwen2.5:3b
```

Make sure the Ollama service is running. DOOM's `doctor` command can check whether the local service and model are available:

```bash
doom doctor
```

## Launch DOOM

After the one-time installation, users do not need to activate the virtual environment or type the Uvicorn command manually.

### Terminal interface

```bash
doom
```

### Web dashboard

```bash
doom web
```

This starts the local web server and opens the dashboard in the default browser at <http://127.0.0.1:8000/dashboard>.

Useful web options:

```bash
doom web --no-browser       # Start without opening a browser
doom web --port 8001        # Use a different local port
doom web --host 127.0.0.1   # Bind to this computer only (the default)
```

**Security:** The default host is `127.0.0.1`, which keeps the dashboard accessible only from the local computer. Do not bind to `0.0.0.0` or expose the dashboard to a network unless you have separately configured appropriate authentication and network protections.

### Other launcher commands

```bash
doom help       # Show available commands
doom version    # Show the installed version
doom doctor    # Check Python dependencies, Ollama and the local model
doom update    # Safely update the current Git branch
```

`doom update` requires a Git clone, an upstream tracking branch and a clean working tree. Close the CLI and web server before updating. It refuses to pull when it detects modified, staged or untracked files. Commit or safely back up your work first. The command uses fast-forward-only Git updates, reinstalls the requirements and validates the updated application before reporting success. It updates the branch that is currently checked out; it does not switch branches.

## Using the CLI

The CLI is chat-first. The top menu provides access to AI Chat, Intelligence, Tasks, Workspace and Settings. AI Chat is the active conversational experience; the other sections are being developed.

Commands are entered in the message area:

| Command | Action |
| --- | --- |
| `/new` | Start a fresh, unsaved conversation draft. |
| `/history` | List saved conversations. |
| `/open 1` | Open a conversation by its number in the latest history list. |
| `/delete 1` | Delete a saved conversation after confirmation. |
| `/help` | Show the CLI command reference. |
| `/exit` | Exit DOOM. |

Starting DOOM, typing into a new draft or using `/new` does not create a database conversation. The first message creates the conversation.

## Using the web dashboard

Open the dashboard with:

```bash
doom web
```

The web interface includes a conversation-history sidebar. Select an older conversation to restore its messages, or start a new chat to create an unsaved draft. Refreshing the dashboard without sending a message does not create an empty saved conversation.

The CLI and web dashboard use the same local agent and SQLite conversation store. A conversation created in one interface can be opened in the other.

## Local data and privacy

- Conversations are stored locally in `database/doom.db` inside the DOOM project folder.
- The database is excluded from Git by `.gitignore` and is not included in the source repository.
- The default model runs locally through Ollama.
- The default web server listens on `127.0.0.1` only.
- Conversation history is not the same as persistent personal memory. User profiles and approval-controlled long-term memory are future features; do not assume they are already implemented.
- Back up `database/doom.db` before moving or deleting the DOOM project folder. The database is preserved by normal code updates, but deleting the project directory also deletes the database unless it has been backed up.

## Troubleshooting

### `doom: command not found`

Open a new terminal after installation. If the command is still not found, add the launcher folder to the current shell PATH:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Check that the launcher exists:

```bash
ls -l ~/.local/bin/doom
```

### Python virtual environment creation fails

On Debian-based distributions, install the system venv support and rerun the installer:

```bash
sudo apt install python3-venv python3-pip
./install.sh
```

### DOOM cannot connect to the AI model

Check the installation:

```bash
doom doctor
```

Confirm Ollama is running and that the model is installed:

```bash
ollama list
ollama pull qwen2.5:3b
```

### The web port is already in use

Use a different port:

```bash
doom web --port 8001
```

### `doom update` refuses to update

The updater intentionally stops if the Git working tree is not clean. Inspect the changes first:

```bash
git status
```

Commit the changes you want to keep or back up and remove only files you know are safe to remove. Then retry `doom update`.

## Removing the launcher

To remove only the global command while keeping the project and its local data, run:

```bash
rm -f ~/.local/bin/doom
```

Then remove the `DOOM LOCAL BIN PATH` block added by the installer from your shell startup file (`~/.bashrc`, `~/.zshrc`, or `~/.profile`; Fish uses `~/.config/fish/conf.d/doom-path.fish`). This does not uninstall Ollama. Keep the project folder if you want to preserve `database/doom.db`; back up that file before deleting or moving the project.

## Development

```bash
git clone --branch dev/v0.4-model-manager --single-branch https://github.com/govarthananbalaji08-eng/DooM.git
cd DooM
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

Run the tests and checks:

```bash
python -m unittest discover -s tests -v
python -m compileall -q app
node --check web/static/app.js
```

Run the interfaces directly during development:

```bash
python -m app.cli.tui
python -m uvicorn app.api.server:app --host 127.0.0.1 --port 8000 --reload
```

## Project status

DOOM is an actively developed local-first personal AI assistant. Current work focuses on making installation and everyday use straightforward, improving the CLI and web experience, and keeping conversations shared between both interfaces. See the GitHub development branch for the latest code and changes.
## Product Architecture

DOOM is an agent-first, multi-interface Personal AI Platform.
AI Chat is one module; the Personal Agent Core coordinates
intelligence, memory, knowledge, tools and user permissions.

Read our official architecture document:

- [Read Product Architecture v1.0](docs/architecture/DOOM_Product_Architecture_v1.0.md)
- [Download Product Architecture v1.0 (DOCX)](docs/architecture/DOOM_Product_Architecture_v1.0.docx)

The architecture defines DOOM's product vision, system design,
model providers, online intelligence, privacy, security,
personal memory, agent execution and development roadmap.
