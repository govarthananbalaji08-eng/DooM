# DOOM installer, launcher and README update

This overlay adds a one-time Linux installer and simple user commands without changing the existing conversation, API, CLI or database code.

## Files included

- `install.sh` — creates/reuses `venv`, installs `requirements.txt`, compiles the app, runs the unittest suite, and registers `~/.local/bin/doom`.
- `app/launcher.py` — implements `doom`, `doom web`, `doom doctor`, `doom update`, `doom version` and `doom help`.
- `README.md` — replaces the short project description with user-facing installation, usage, privacy, troubleshooting, update and developer documentation.
- `tests/test_launcher.py` — launcher argument and command tests.

## Safety behaviour

- The installer refuses to run as root and never uses `sudo`.
- It installs Python dependencies into the project's `venv` only.
- It does not install Ollama or download a model automatically.
- It binds the web server to `127.0.0.1` by default.
- It does not touch `database/doom.db`.
- An existing unrelated `~/.local/bin/doom` file is backed up before the DOOM launcher is written.
- `doom update` refuses to pull if the Git working tree contains staged, modified or untracked files. It uses `git pull --ff-only` and runs Python compilation and unit tests after pulling.

## Apply

Extract this archive into the root of the existing DOOM repository so the files overlay the project:

```bash
cd ~/DOOM
tar -xzf ~/Downloads/doom-launcher-readme-update.tar.gz
chmod +x install.sh
./install.sh
```

Open a new terminal after installation, or add `~/.local/bin` to the current terminal's PATH:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then check:

```bash
doom version
doom help
doom doctor
```

## Validation performed on the prepared source copy

- Python application and test compilation: passed.
- `node --check web/static/app.js`: passed.
- `bash -n install.sh`: passed.
- 13 unittest cases: passed.
- `doom version` and `doom help`: passed.
- Local Uvicorn smoke test: `/health`, `/dashboard`, and all four local vendor asset URLs returned HTTP 200.
- Installer smoke test: launcher creation, PATH configuration and running the generated command from another working directory passed. The package-install commands were simulated in that smoke test; a full dependency download could not be tested in this network-restricted preparation environment.

The CLI itself was not interactively exercised in this environment because Textual is not installed here. The user's existing Parrot OS environment should perform the final CLI check after applying the overlay.
